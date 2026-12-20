"""Kiểm thử, build Windows và biên dịch bộ cài; không thay đổi MySQL."""
import argparse
import ast
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tokenize

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "release_output"
NAME = "StudentGradeManager"
DIST = OUT / "dist" / NAME
SETUP = OUT / "setup" / "StudentGradeManager_Setup.exe"
LOGS = OUT / "verification"
TABLES = {
    "roles": {"role_id", "role_name"},
    "users": {"user_id","username","full_name","password_hash","role_id","is_active"},
    "classes": {"class_id","class_code"},
    "students": {"student_id","student_code","full_name","class_id","is_active"},
    "subjects": {"subject_id","subject_code","subject_name"},
    "semesters": {"semester_id","semester_name","academic_year"},
    "course_sections": {"section_id","section_code","subject_id","semester_id","lecturer_id"},
    "enrollments": {"enrollment_id","student_id","section_id"},
    "grades": {"grade_id","enrollment_id","attendance_score","midterm_score","final_score","total_score","note"},
}
REQUIRED = ("main.py","api_server.py","sgm_release.py","config/settings.py","config/database.py","views/dashboard_view.py",
            "views/login_view.py","views/student_view.py","views/section_view.py",
            "views/grade_view.py","views/statistics_view.py","views/api_view.py",
            "api/api_server.py","services/report_service.py")
DEPENDENCIES = ("customtkinter","mysql.connector","dotenv","bcrypt","flask","requests",
                "matplotlib","openpyxl","reportlab")


def validate_source(root=ROOT):
    missing=[name for name in REQUIRED if not (root/name).is_file() or not (root/name).stat().st_size]
    if missing:
        raise RuntimeError("Thiếu file: "+", ".join(missing))
    files=[root/"main.py",root/"api_server.py",root/"sgm_release.py"]
    for folder in ("config","models","repositories","services","views","utils","api","tests"):
        files.extend((root/folder).rglob("*.py"))
    for path in files:
        if path.is_file():
            with tokenize.open(path) as f:
                compile(f.read(),str(path),"exec")
    return len([path for path in files if path.is_file()])


def missing_dependencies():
    missing=[]
    for name in DEPENDENCIES:
        try:
            found=importlib.util.find_spec(name)
        except (ModuleNotFoundError,ValueError):
            found=None
        if found is None:
            missing.append(name)
    return missing


def verify_database():
    from config.database import fetch_one, fetch_all
    info = fetch_one("SELECT DATABASE() AS db_name, VERSION() AS version")
    if not info or not info["db_name"]:
        raise RuntimeError("Kết nối chưa chọn cơ sở dữ liệu.")
    rows=fetch_all("""
        SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name, EXTRA AS extra
        FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE()
    """)
    by_table={}
    for row in rows:
        by_table.setdefault(row["table_name"], {})[row["column_name"]]=row["extra"] or ""
    errors=[]
    for table, columns in TABLES.items():
        if table not in by_table:
            errors.append(table+" (thiếu bảng)")
        else:
            errors.extend(table+"."+c for c in sorted(columns-by_table[table].keys()))
    if errors:
        raise RuntimeError("Thiếu bảng/cột: "+", ".join(errors))
    if "GENERATED" not in by_table["grades"]["total_score"].upper():
        raise RuntimeError("grades.total_score không phải cột GENERATED theo thiết kế trước.")
    from api.api_server import create_app
    health=create_app().test_client().get("/api/v1/health")
    if health.status_code!=200 or not health.json.get("ok"):
        raise RuntimeError("API health không xác nhận kết nối MySQL.")
    print("MySQL:",info["version"],"| 9 bảng và cột chính: OK | API health: HTTP 200")
    return info["db_name"]


def run_check():
    LOGS.mkdir(parents=True, exist_ok=True)
    print("Python:",sys.version.split()[0])
    missing=missing_dependencies()
    if missing:
        raise RuntimeError("Thiếu thư viện: "+", ".join(missing))
    print("Số file Python biên dịch kiểm tra:",validate_source())
    # MySQL chỉ SELECT; lỗi bất kỳ được xử lý, không in mật khẩu/cấu hình.
    try:
        database=verify_database()
    except Exception as exc:
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError("Kiểm tra MySQL thất bại: "+type(exc).__name__+". Kiểm tra MySQL84 và .env.") from None
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    path=LOGS/("unit_tests_"+stamp+".txt")
    result=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p","test_*.py","-v"],
                          cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          encoding="utf-8",errors="replace",
                          env={**os.environ,"PYTHONIOENCODING":"utf-8"})
    print(result.stdout)
    path.write_text(result.stdout,encoding="utf-8")
    print("Log:",path.relative_to(ROOT))
    if result.returncode:
        raise RuntimeError("Có bài kiểm thử không đạt; dừng build.")
    if "Ran 0 tests" in result.stdout:
        raise RuntimeError("Không phát hiện bài kiểm thử.")
    print("KIEM TRA TU DONG THANH CONG")
    return database


def _literal_password(node):
    return isinstance(node,ast.Constant) and isinstance(node.value,str) and bool(node.value.strip())


def suspicious_password(path):
    """Phát hiện các mẫu hardcode phổ biến; không phải kiểm toán secret đầy đủ."""
    with tokenize.open(path) as f: tree=ast.parse(f.read())
    issues=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Assign):
            names=[t.id.lower() for t in node.targets if isinstance(t,ast.Name)]
            if any("password" in name or name=="db_pass" for name in names) and _literal_password(node.value):
                issues.append(node.lineno)
        if isinstance(node,ast.Dict):
            for key,value in zip(node.keys,node.values):
                if isinstance(key,ast.Constant) and isinstance(key.value,str) and "password" in key.value.lower() and _literal_password(value):
                    issues.append(node.lineno)
        if isinstance(node,ast.Call):
            for kw in node.keywords:
                if kw.arg and "password" in kw.arg.lower() and _literal_password(kw.value):
                    issues.append(node.lineno)
            if node.args and isinstance(node.args[0],ast.Constant) and isinstance(node.args[0].value,str):
                key=node.args[0].value.lower()
                fn=node.func
                if (("password" in key or key=="db_pass") and isinstance(fn,ast.Attribute)
                        and fn.attr in ("getenv","get") and len(node.args)>1 and _literal_password(node.args[1])):
                    issues.append(node.lineno)
    return sorted(set(issues))


def make_env_example(env_path, output, db_name):
    from dotenv import dotenv_values
    keys=dotenv_values(env_path,interpolate=False)
    if not keys:
        raise RuntimeError(".env thiếu biến cấu hình. Không đóng gói mật khẩu từ mã nguồn.")
    lines=["# Mau cau hinh - KHONG chua mat khau that."]
    for key in keys:
        if not key.replace("_","").isalnum():
            raise RuntimeError("Tên biến trong .env không hợp lệ.")
        # Giữ tên khóa thực tế nhưng không sao chép giá trị bí mật.
        upper=key.upper()
        value = "127.0.0.1" if upper in ("DB_HOST","MYSQL_HOST") else "3306" if upper in ("DB_PORT","MYSQL_PORT") else ""
        if upper in ("DB_NAME","DB_DATABASE","MYSQL_DATABASE","DATABASE_NAME"):
            value=json.dumps(db_name,ensure_ascii=False)
        lines.append(f"{key}={value}")
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text("\n".join(lines)+"\n",encoding="utf-8")


def copy_local_config(source):
    from sgm_release import data_directory
    folder=data_directory()
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/".env"
    if not dest.exists():
        shutil.copyfile(source,dest)
        print("Đã sao chép cấu hình riêng tới:",dest)
    elif dest.read_bytes()!=source.read_bytes():
        print("Giữ nguyên .env đã có:",dest)
        print("Nếu sai cấu hình, hãy tự cập nhật file này; không ghi đè tự động.")
    else:
        print("Cấu hình riêng đã sẵn sàng.")


def find_iscc(explicit=None):
    if explicit:
        path=Path(explicit)
        if not path.is_file():
            raise RuntimeError("Không tìm thấy ISCC.exe tại đường dẫn đã chọn.")
        return str(path)
    found=shutil.which("ISCC.exe")
    if found:
        return found
    bases=[os.environ.get(k) for k in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA")]
    for base in filter(None,bases):
        for sub in ("Inno Setup 6","Inno Setup 7","Programs/Inno Setup 6","Programs/Inno Setup 7"):
            path=Path(base)/sub/"ISCC.exe"
            if path.is_file():
                return str(path)
    return None


def build(copy_config=False):
    if os.name!="nt":
        raise RuntimeError("Hãy build EXE Windows trên Windows, không build từ Linux.")
    if importlib.util.find_spec("PyInstaller") is None:
        raise RuntimeError("Thiếu PyInstaller. Chạy python -m pip install pyinstaller")
    env=ROOT/".env"
    if not env.is_file():
        raise RuntimeError("Không tìm thấy .env. Cần cấu hình MySQL qua file .env trước.")
    for filename in ("config/settings.py","config/database.py"):
        issues=suspicious_password(ROOT/filename)
        if issues:
            raise RuntimeError(f"Phát hiện khả năng hardcode mật khẩu trong {filename}, dòng {issues}. Chuyển mật khẩu sang .env trước.")
    db_name=run_check()
    template=OUT/"generated"/"sgm.env.example"
    make_env_example(env,template,db_name)
    if copy_config:
        copy_local_config(env)  # chỉ bản cục bộ của người dùng, không đưa vào dist
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"spec").mkdir(parents=True,exist_ok=True)
    args=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed",
          "--name",NAME,"--distpath",str(OUT/"dist"),"--workpath",str(OUT/"build"),
          "--specpath",str(OUT/"spec"),"--paths",str(ROOT),
          "--collect-all","customtkinter","--collect-all","mysql.connector",
          "--collect-data","reportlab","--hidden-import","main",
          "--hidden-import","matplotlib.backends.backend_tkagg",
          "--add-data",str(template)+":."]
    for package in ("views","services","repositories","models","utils","config","api"):
        args.extend(["--collect-submodules",package])
    assets=ROOT/"assets"
    if assets.is_dir():
        for path in assets.rglob("*"):
            if path.is_file() and path.suffix.lower() in (".png",".jpg",".jpeg",".ico",".ttf",".otf",".webp",".gif"):
                args.extend(["--add-data",str(path)+":"+str(path.parent.relative_to(ROOT))])
    args.append(str(ROOT/"sgm_release.py"))
    subprocess.run(args,cwd=ROOT,check=True)
    exe=DIST/(NAME+".exe")
    if not exe.is_file():
        raise RuntimeError("PyInstaller không tạo EXE mong đợi.")
    # Kiểm tra bản phân phối không có file cấu hình bí mật/dump.
    for path in DIST.rglob("*"):
        if path.is_file() and (path.name.lower()==".env" or path.suffix.lower() in (".sql",".bak")):
            raise RuntimeError("Phát hiện file cấu hình/dump không mong muốn trong dist; không phát hành.")
    print("EXE:",exe)
    print("Giữ nguyên toàn bộ thư mục dist, không tách riêng EXE.")


def installer(explicit=None):
    if os.name!="nt":
        raise RuntimeError("Inno Setup cần Windows.")
    if not (DIST/(NAME+".exe")).is_file():
        raise RuntimeError("Hãy build EXE trước.")
    iscc=find_iscc(explicit)
    if not iscc:
        raise RuntimeError("Chưa tìm thấy Inno Setup. Cài Inno Setup hoặc chỉ định --iscc.")
    for path in DIST.rglob("*"):
        if path.is_file() and (path.name.lower()==".env" or path.suffix.lower() in (".sql",".bak")):
            raise RuntimeError("Không đóng gói file bí mật hoặc SQL dump.")
    subprocess.run([iscc,str(ROOT/"installer"/"StudentGradeManager.iss")],cwd=ROOT,check=True)
    if not SETUP.is_file():
        raise RuntimeError("Không tìm thấy file Setup sau biên dịch.")
    print("BO CAI DAT:",SETUP)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["check","build","installer"])
    parser.add_argument("--copy-config",action="store_true",help="Sao chép .env vào thư mục riêng, không đưa vào bộ cài.")
    parser.add_argument("--iscc",help="Đường dẫn ISCC.exe nếu cần.")
    args=parser.parse_args()
    os.chdir(ROOT)
    try:
        if args.mode=="check":
            run_check()
        elif args.mode=="build":
            build(args.copy_config)
        else:
            installer(args.iscc)
    except (RuntimeError,OSError,SyntaxError,subprocess.CalledProcessError) as exc:
        print("LOI:",exc)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
