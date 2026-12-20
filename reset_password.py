from getpass import getpass
from config.database import fetch_one, execute_query
from utils.security import hash_password


def main():
    username = input("Nhập tên tài khoản cần đặt lại: ").strip()

    user = fetch_one(
        "SELECT user_id FROM users WHERE username = %s",
        (username,)
    )

    if not user:
        print("Tài khoản không tồn tại!")
        return

    password = getpass("Nhập mật khẩu mới: ")
    confirm = getpass("Nhập lại mật khẩu mới: ")

    if len(password) < 6:
        print("Mật khẩu phải có ít nhất 6 ký tự!")
        return

    if len(password.encode("utf-8")) > 72:
        print("Mật khẩu không được vượt quá 72 byte!")
        return

    if password != confirm:
        print("Mật khẩu không trùng khớp!")
        return

    execute_query(
        """
        UPDATE users
        SET password_hash = %s
        WHERE user_id = %s
        """,
        (hash_password(password), user["user_id"])
    )

    print(f"Đặt lại mật khẩu cho {username} thành công!")


if __name__ == "__main__":
    main()