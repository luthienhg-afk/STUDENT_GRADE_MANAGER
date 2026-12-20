"""Điểm khởi động bản phát hành Windows: cấu hình cục bộ + Flask + desktop."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import threading


def data_directory():
    return Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".local/share")) / "StudentGradeManager"


def bundled(name):
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


def prepare_environment(frozen):
    from dotenv import load_dotenv
    root = Path(__file__).resolve().parent
    if not frozen:
        load_dotenv(root / ".env", override=False)
        return True
    data = data_directory()
    data.mkdir(parents=True, exist_ok=True)
    env = data / ".env"
    if not env.is_file():
        template = bundled("sgm.env.example")
        if template.is_file():
            shutil.copyfile(template, env)
        else:
            raise RuntimeError("Thiếu mẫu cấu hình cơ sở dữ liệu.")
        from tkinter import Tk, messagebox
        root_widget = Tk()
        root_widget.withdraw()
        try:
            messagebox.showinfo("Cấu hình MySQL",
                "Lần đầu chạy, hãy nhập thông tin MySQL vào file .env vừa tạo, lưu lại rồi mở ứng dụng lần nữa.\n\n" + str(env))
            if os.name == "nt":
                subprocess.Popen(["notepad.exe",str(env)])
        finally:
            root_widget.destroy()
        return False
    load_dotenv(env, override=False)
    os.chdir(data)
    return True


def start_api():
    """Chạy API trong tiến trình GUI; chỉ bind loopback, đóng khi GUI kết thúc."""
    from werkzeug.serving import make_server
    from api.api_server import create_app
    try:
        # Werkzeug sẽ lỗi nếu cổng đã được dùng; không dừng tiến trình khác.
        server = make_server("127.0.0.1", 5050, create_app(), threaded=True)
    except (OSError, SystemExit):
        return None
    thread = threading.Thread(target=server.serve_forever, daemon=True, name="SGM-API")
    thread.start()
    return server, thread


def stop_api(handle):
    if handle is not None:
        server, thread = handle
        server.shutdown()
        thread.join(timeout=3)
        server.server_close()


def main():
    frozen = getattr(sys, "frozen", False)
    log = None
    handle = None
    try:
        if frozen:
            folder = data_directory()
            folder.mkdir(parents=True, exist_ok=True)
            if sys.stdout is None or sys.stderr is None:
                log = (folder / "runtime.log").open("a", encoding="utf-8", buffering=1)
                if sys.stdout is None:
                    sys.stdout = log
                if sys.stderr is None:
                    sys.stderr = log
        if not prepare_environment(frozen):
            return
        handle = start_api()
        # main.py gốc được phân tích bằng --hidden-import main và chạy như script.
        runpy.run_module("main", run_name="__main__", alter_sys=True)
    except Exception as exc:
        if not frozen:
            raise
        print("Startup error:", type(exc).__name__)
        from tkinter import Tk, messagebox
        widget = Tk()
        widget.withdraw()
        try:
            messagebox.showerror("Student Grade Manager",
                "Không thể mở ứng dụng. Kiểm tra dịch vụ MySQL và cấu hình .env tại:\n"
                + str(data_directory()) + "\nLoại lỗi: " + type(exc).__name__)
        finally:
            widget.destroy()
    finally:
        stop_api(handle)
        if log is not None:
            sys.stdout = None
            sys.stderr = None
            log.close()


if __name__ == "__main__":
    main()
