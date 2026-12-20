"""Quan ly tai khoan Admin/Giang vien, chi danh cho Admin."""
import re
from repositories import account_repository as repo
from utils.security import hash_password

ROLES = ("ADMIN", "LECTURER")
MIN_PASSWORD_LENGTH = 6


def require_admin(user):
    if user.get("role_name") != "ADMIN" or not user.get("user_id"):
        raise PermissionError("Chỉ quản trị viên có quyền quản lý tài khoản.")
    actor = repo.get_actor(user["user_id"])
    if not actor or not actor["is_active"] or actor["role_name"] != "ADMIN":
        raise PermissionError("Tài khoản không còn quyền quản trị.")


def list_accounts(user, keyword=""):
    require_admin(user)
    return repo.list_accounts(keyword.strip())


def validate_profile(full_name, email):
    name = full_name.strip()
    email = email.strip()
    if not name or len(name) > 100:
        raise ValueError("Họ tên phải có từ 1 đến 100 ký tự.")
    if any(c.isdigit() for c in name):
        raise ValueError("Họ tên không được chứa chữ số.")
    if email and (len(email) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)):
        raise ValueError("Email không hợp lệ.")
    return name, email or None


def validate_password(password, confirm):
    if len(password) < MIN_PASSWORD_LENGTH or len(password.encode("utf-8")) > 72:
        raise ValueError(f"Mật khẩu phải có ít nhất {MIN_PASSWORD_LENGTH} ký tự và không quá 72 byte.")
    if not password.strip():
        raise ValueError("Mật khẩu không được chỉ chứa khoảng trắng.")
    if password != confirm:
        raise ValueError("Hai mật khẩu không trùng khớp.")


def create_account(user, data):
    require_admin(user)
    username = data["username"].strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        raise ValueError("Tên đăng nhập gồm 3–50 ký tự: chữ, số, dấu chấm, gạch ngang hoặc gạch dưới.")
    role_name = data.get("role_name")
    if role_name not in ROLES:
        raise ValueError("Vui lòng chọn vai trò Admin hoặc Giảng viên.")
    name, email = validate_profile(data["full_name"], data["email"])
    validate_password(data["password"], data["confirm"])
    count = repo.create_account(user["user_id"], username, name, email,
                                hash_password(data["password"]), role_name)
    if count != 1:
        raise ValueError("Không tạo được tài khoản. Kiểm tra vai trò và quyền truy cập.")
    return count


def _require_target(user, target_id):
    require_admin(user)
    if target_id == user["user_id"]:
        raise PermissionError("Không được thay đổi tài khoản đang đăng nhập.")
    target = repo.get_target(target_id)
    if not target or target["role_name"] not in ROLES:
        raise PermissionError("Không tìm thấy tài khoản hợp lệ.")
    if target["username"].lower() == "admin":
        raise PermissionError("Tài khoản admin gốc được bảo vệ.")
    return target


def update_account(user, target_id, data):
    _require_target(user, target_id)
    name, email = validate_profile(data["full_name"], data["email"])
    return repo.update_account(user["user_id"], target_id, name, email)


def set_active(user, target_id, is_active):
    _require_target(user, target_id)
    if not isinstance(is_active, bool):
        raise ValueError("Trạng thái tài khoản không hợp lệ.")
    return repo.set_active(user["user_id"], target_id, is_active)


def delete_account(user, target_id):
    _require_target(user, target_id)
    return repo.delete_account(user["user_id"], target_id)
