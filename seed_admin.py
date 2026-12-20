"""Chỉ dùng sau khi import schema trên cơ sở dữ liệu mới, chưa có người dùng."""
from getpass import getpass
from config.database import get_connection
from utils.security import hash_password


def main():
    print("Chỉ chạy trên CSDL mới, trống bảng users; không dùng để reset mật khẩu.")
    if input("Nhập CREATE để xác nhận tạo tài khoản quản trị đầu tiên: ").strip() != "CREATE":
        return
    password=getpass("Mật khẩu admin mới (tối thiểu 6 ký tự, nên dùng dài hơn): ")
    repeated=getpass("Nhập lại: ")
    if password!=repeated or len(password)<6 or len(password.encode("utf-8"))>72 or not password.strip():
        raise ValueError("Mật khẩu không hợp lệ hoặc không khớp.")
    conn=get_connection()
    try:
        conn.start_transaction()
        cursor=conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT COUNT(*) AS n FROM users")
            if cursor.fetchone()["n"]!=0:
                raise ValueError("Đã có tài khoản; dừng, không sửa dữ liệu.")
            for role,description in (("ADMIN","Quản trị viên hệ thống"),("LECTURER","Giảng viên")):
                cursor.execute("SELECT role_id FROM roles WHERE role_name=%s",(role,))
                if cursor.fetchone() is None:
                    cursor.execute("INSERT INTO roles(role_name,description) VALUES(%s,%s)",(role,description))
            cursor.execute("SELECT role_id FROM roles WHERE role_name=%s",("ADMIN",))
            role_id=cursor.fetchone()["role_id"]
            cursor.execute("""INSERT INTO users(username,full_name,email,password_hash,role_id,is_active)
                            VALUES(%s,%s,%s,%s,%s,TRUE)""",
                           ("admin","Quản trị viên","admin@example.com",hash_password(password),role_id))
            conn.commit()
            print("Đã tạo admin. Đăng nhập rồi thêm dữ liệu và tài khoản giảng viên qua giao diện.")
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


if __name__=="__main__":
    main()
