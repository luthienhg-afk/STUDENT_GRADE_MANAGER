"""Chạy API từ thư mục gốc dự án: python api_server.py."""
from api.api_server import create_app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5050, debug=False, use_reloader=False)
