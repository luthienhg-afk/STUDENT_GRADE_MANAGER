import re
from datetime import date
from repositories import student_repository as repo


def require_admin(user):

    if user["role_name"] != "ADMIN":
        raise PermissionError(
            "Bạn không có quyền thực hiện chức năng này."
        )


def get_students(user, keyword=""):

    if user["role_name"] == "ADMIN":
        return repo.get_students(keyword.strip())

    if user["role_name"] == "LECTURER":

        return repo.get_students(
            keyword.strip(),
            user["user_id"]
        )

    raise PermissionError("Không có quyền truy cập.")


def get_classes(user):

    require_admin(user)
    return repo.get_classes()


def validate_student(data):

    code = data["student_code"].strip()
    name = data["full_name"].strip()

    if not code:
        raise ValueError("Mã sinh viên không được để trống.")

    if not name:
        raise ValueError("Họ tên không được để trống.")

    if len(code) > 20:
        raise ValueError("Mã sinh viên tối đa 20 ký tự.")

    if len(name) > 100:
        raise ValueError("Họ tên tối đa 100 ký tự.")

    if not re.fullmatch(r"[A-Za-z0-9_-]+", code):
        raise ValueError("Mã sinh viên không hợp lệ.")

    if not data["class_id"]:
        raise ValueError("Vui lòng chọn lớp sinh viên.")

    birthday = data["date_of_birth"].strip()

    if birthday:

        try:
            birthday = date.fromisoformat(birthday)

        except ValueError:
            raise ValueError(
                "Ngày sinh phải theo định dạng YYYY-MM-DD."
            )

        if birthday > date.today():
            raise ValueError("Ngày sinh không hợp lệ.")

    else:
        birthday = None

    email = data["email"].strip()

    if email and (
        len(email) > 100
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
    ):
        raise ValueError("Email không hợp lệ.")

    phone = data["phone"].strip()

    if phone and not re.fullmatch(r"\+?[0-9]{8,14}", phone):
        raise ValueError("Số điện thoại không hợp lệ.")

    address = data["address"].strip()

    if len(address) > 255:
        raise ValueError("Địa chỉ quá dài.")

    gender = data["gender"]

    if gender not in ("Nam", "Nữ", "Khác", ""):
        raise ValueError("Giới tính không hợp lệ.")

    return (
        code,
        name,
        birthday,
        gender or None,
        email or None,
        phone or None,
        address or None,
        data["class_id"],
        int(data["is_active"])
    )


def add_student(user, data):

    require_admin(user)

    return repo.add_student(
        validate_student(data)
    )


def update_student(user, student_id, data):

    require_admin(user)

    return repo.update_student(
        student_id,
        validate_student(data)
    )


def delete_student(user, student_id):

    require_admin(user)

    return repo.delete_student(student_id)