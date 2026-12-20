from repositories.user_repository import find_by_username
from utils.security import verify_password


def login(username, password):

    username = username.strip()

    if not username or not password:
        return False, "Vui lòng nhập đầy đủ thông tin.", None

    user = find_by_username(username)

    if not user:
        return False, "Sai tên đăng nhập hoặc mật khẩu.", None

    if not verify_password(
        password,
        user["password_hash"]
    ):
        return False, "Sai tên đăng nhập hoặc mật khẩu.", None

    if not user["is_active"]:
        return False, "Tài khoản đã bị khóa.", None

    if user["role_name"] not in ("ADMIN", "LECTURER"):
        return False, "Tài khoản không có quyền truy cập.", None

    # Khong truyen mat khau da bam sang giao dien
    user.pop("password_hash", None)

    return True, "Đăng nhập thành công!", user