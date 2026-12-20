"""Gom source, schema-only, tài liệu và bộ cài sau khi nghiệm thu."""
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from importlib.metadata import version, PackageNotFoundError
from finalize_project import suspicious_password

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"release_output"


def main():
    setup=OUT/"setup"/"StudentGradeManager_Setup.exe"
    if not setup.is_file():
        raise SystemExit("Chưa có Setup.exe. Hãy build, tạo bộ cài và kiểm tra trước.")
    schemas=sorted(OUT.glob("schema_*.sql"),key=lambda p:p.stat().st_mtime,reverse=True)
    if not schemas:
        raise SystemExit("Chưa xuất schema. Chạy export_schema.ps1 trước.")
    schema=schemas[0]
    # Không nhận dump có dữ liệu, chỉ chấp nhận schema do chính script export tạo.
    text=schema.read_text(encoding="utf-8",errors="replace")
    if "INSERT INTO " in text.upper() or "REPLACE INTO " in text.upper():
        raise SystemExit("Schema có lệnh ghi dữ liệu; dừng để tránh đưa dữ liệu thật vào hồ sơ.")
    document=ROOT/"HUONG_DAN_XAY_DUNG_STUDENT_GRADE_MANAGER.docx"
    if not document.is_file():
        raise SystemExit("Thiếu tài liệu DOCX. Hãy đặt file vào thư mục gốc dự án.")
    sources=[]
    for filename in ("main.py","api_server.py","check_db.py","finalize_project.py","sgm_release.py","seed_admin.py",
                     "package_submission.py","export_schema.ps1","HUONG_DAN_FINAL.md","installer/StudentGradeManager.iss"):
        p=ROOT/filename
        if p.is_file():sources.append(p)
    for folder in ("api","config","models","repositories","services","utils","views","tests"):
        sources.extend(p for p in (ROOT/folder).rglob("*.py") if "__pycache__" not in p.parts)
    for p in sources:
        if p.suffix==".py" and p.is_relative_to(ROOT/"config") and suspicious_password(p):
            raise SystemExit("Kiểm tra hardcode mật khẩu trong "+str(p.relative_to(ROOT)))
    for p in (ROOT/"assets").rglob("*"):
        if p.is_file() and p.suffix.lower() in (".png",".jpg",".jpeg",".ico",".ttf",".otf",".webp",".gif"):
            sources.append(p)
    requirements=[]
    for package in ("customtkinter","mysql-connector-python","python-dotenv","bcrypt","flask","requests","matplotlib","openpyxl","reportlab","pyinstaller","pillow"):
        try: requirements.append(package+"=="+version(package))
        except PackageNotFoundError: raise SystemExit("Thiếu thư viện: "+package)
    print("Hồ sơ gồm source, schema, tài liệu và Setup; không có .env hay dữ liệu điểm.")
    print("Hãy kiểm tra source không có mật khẩu, token, tài khoản thật hoặc ảnh chứa dữ liệu riêng.")
    if input("Đã kiểm tra và nghiệm thu bản cài? Nhập PACK: ").strip()!="PACK":
        return
    dest=OUT/("STUDENT_GRADE_MANAGER_NOP_BAI_"+datetime.now().strftime("%Y%m%d_%H%M%S")+".zip")
    with ZipFile(dest,"w",ZIP_DEFLATED,allowZip64=True) as z:
        for p in sources:z.write(p,"source/"+p.relative_to(ROOT).as_posix())
        z.writestr("source/requirements.txt","\n".join(requirements)+"\n")
        template=OUT/"generated"/"sgm.env.example"
        if template.is_file():z.write(template,"source/.env.example")
        z.write(schema,"database/schema.sql")
        z.write(document,"documentation/"+document.name)
        z.write(setup,"installer/"+setup.name)
        logs=sorted((OUT/"verification").glob("unit_tests_*.txt"),key=lambda p:p.stat().st_mtime,reverse=True)
        if logs:z.write(logs[0],"tests/unit_tests.txt")
    with ZipFile(dest) as z:
        if z.testzip():raise RuntimeError("File ZIP bị lỗi.")
    print(dest)


if __name__=="__main__":main()
