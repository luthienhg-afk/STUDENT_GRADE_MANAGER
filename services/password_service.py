"""Nghiep vu doi mat khau va dat lai mat khau giang vien."""
from config.database import fetch_one, fetch_all, execute_query
from utils.security import hash_password, verify_password


def _get_actor(user):
    actor = fetch_one("""
        SELECT u.user_id, u.password_hash, u.is_active, r.role_name
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE u.user_id = %s
        LIMIT 1
    """, (user["user_id"],))

    if not actor or not actor["is_active"] or actor["role_name"] not in ("ADMIN", "LECTURER"):
        raise PermissionError("Tài khoản không còn quyền truy cập.")
    return actor


def _reauthenticate(user, current_password, admin_only=False):
    actor = _get_actor(user)
    if admin_only and actor["role_name"] != "ADMIN":
        raise PermissionError("Chỉ quản trị viên được đặt lại mật khẩu giảng viên.")
    if not current_password or not verify_password(current_password, actor["password_hash"]):
        raise ValueError("Mật khẩu hiện tại không chính xác.")
    return actor


def _validate_new_password(new_password, confirm):
    if len(new_password) < 12:
        raise ValueError("Mật khẩu mới phải có ít nhất 12 ký tự.")
    if len(new_password.encode("utf-8")) > 72:
        raise ValueError("Mật khẩu mới không được vượt quá 72 byte.")
    if new_password != confirm:
        raise ValueError("Hai mật khẩu mới không trùng khớp.")
    if not new_password.strip():
        raise ValueError("Mật khẩu không được chỉ chứa khoảng trắng.")


def change_password(user, current_password, new_password, confirm):
    actor = _reauthenticate(user, current_password)
    _validate_new_password(new_password, confirm)
    if verify_password(new_password, actor["password_hash"]):
        raise ValueError("Mật khẩu mới phải khác mật khẩu hiện tại.")

    affected = execute_query("""
        UPDATE users
        SET password_hash = %s
        WHERE user_id = %s AND is_active = TRUE
          AND BINARY password_hash = BINARY %s
    """, (hash_password(new_password), actor["user_id"], actor["password_hash"]))

    if affected != 1:
        raise ValueError("Tài khoản đã thay đổi. Vui lòng đăng nhập lại và thử lại.")


def list_lecturers(user):
    actor = _get_actor(user)
    if actor["role_name"] != "ADMIN":
        raise PermissionError("Chỉ quản trị viên được xem danh sách đặt lại mật khẩu.")
    return fetch_all("""
        SELECT u.user_id, u.username, u.full_name
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE r.role_name = 'LECTURER' AND u.is_active = TRUE
        ORDER BY u.username
    """)


def reset_lecturer_password(user, lecturer_id, admin_password, new_password, confirm):
    actor = _reauthenticate(user, admin_password, admin_only=True)
    _validate_new_password(new_password, confirm)
    if not lecturer_id or actor["user_id"] == lecturer_id:
        raise ValueError("Vui lòng chọn tài khoản giảng viên hợp lệ.")

    # Kiem tra vai tro cua tai khoan dich ngay trong cau UPDATE.
    affected = execute_query("""
        UPDATE users u
        JOIN roles r ON u.role_id = r.role_id
        SET u.password_hash = %s
        WHERE u.user_id = %s
          AND r.role_name = 'LECTURER'
          AND u.is_active = TRUE
    """, (hash_password(new_password), lecturer_id))

    if affected != 1:
        raise ValueError("Không tìm thấy tài khoản giảng viên đang hoạt động.")
