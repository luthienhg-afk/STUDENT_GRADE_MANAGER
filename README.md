# STUDENT GRADE MANAGER

He thong quan ly diem thi sinh vien bang Python Desktop.

## Cong nghe

- Python 3.13
- CustomTkinter
- MySQL 8.4
- Flask REST API
- Matplotlib
- Openpyxl
- ReportLab
- bcrypt
- unittest
- PyInstaller
- Inno Setup

## Chuc nang

- Dang nhap va phan quyen
- Quan ly tai khoan
- Quan ly sinh vien, lop hoc
- Quan ly mon hoc, hoc ky
- Quan ly lop hoc phan
- Dang ky hoc phan
- Nhap va quan ly diem thi
- Thong ke va bao cao
- Xuat Excel, PDF
- Ket noi REST API

## Cai dat

1. Cai Python va MySQL Server.
2. Tao moi truong ao:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

3. Cai thu vien:

    python -m pip install -r requirements.txt

4. Import database/schema.sql va database/sample_data.sql.
5. Cai dat tai khoan MySQL theo database/create_db_user.sql.
   Thay YOUR_PASSWORD bang mat khau rieng truoc khi chay SQL.
6. Tao file .env tu .env.example va cau hinh ket noi MySQL.
7. Tao tai khoan Admin:

    python seed_admin.py

8. Chay ung dung:

    python main.py

## REST API

    python api_server.py

## Kiem tra co so du lieu

    python check_db.py

## Unit Test

    python -m unittest discover -s tests -v

Ket qua kiem thu gan nhat: 128/128 tests passed.

## Bao mat

Khong chia se file .env, mat khau MySQL va du lieu ca nhan.
Moi thanh vien su dung co so du lieu MySQL rieng khi phat trien.
