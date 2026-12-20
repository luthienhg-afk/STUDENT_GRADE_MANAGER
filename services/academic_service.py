"""Nghiep vu va phan quyen hoc phan."""
import re
from repositories import academic_repository as repo
from repositories.account_repository import get_actor


def require_user(user, admin_only=False):
    if user.get("role_name") not in ("ADMIN", "LECTURER") or not user.get("user_id"):
        raise PermissionError("Bạn không có quyền truy cập.")
    actor = get_actor(user["user_id"])
    if not actor or not actor["is_active"] or actor["role_name"] != user["role_name"]:
        raise PermissionError("Tài khoản không còn quyền truy cập. Vui lòng đăng nhập lại.")
    if admin_only and actor["role_name"] != "ADMIN":
        raise PermissionError("Chỉ quản trị viên được thay đổi dữ liệu.")
    return actor["role_name"]


def list_sections(user, keyword=""):
    role = require_user(user)
    return repo.list_sections(keyword.strip(), None if role == "ADMIN" else user["user_id"])


def section_options(user):
    require_user(user, admin_only=True)
    return repo.list_subjects(), repo.list_semesters(), repo.list_lecturers()


def _positive_id(value, label, optional=False):
    if optional and value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"Vui lòng chọn {label} hợp lệ.")
    return value


def validate_section(data, original=None):
    code = data["section_code"].strip()
    name = data["section_name"].strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", code):
        raise ValueError("Mã học phần gồm 1–30 ký tự chữ, số, gạch ngang hoặc gạch dưới.")
    if not name or len(name) > 100:
        raise ValueError("Tên lớp học phần phải có từ 1 đến 100 ký tự.")
    subject_id = _positive_id(data.get("subject_id"), "môn học")
    semester_id = _positive_id(data.get("semester_id"), "học kỳ")
    lecturer_id = _positive_id(data.get("lecturer_id"), "giảng viên", optional=True)
    if lecturer_id is not None and (original is None or lecturer_id != original["lecturer_id"]):
        lecturer = repo.get_lecturer(lecturer_id)
        if not lecturer or not lecturer["is_active"]:
            raise ValueError("Chỉ có thể phân công giảng viên đang hoạt động.")
    return code, name, subject_id, semester_id, lecturer_id


def add_section(user, data):
    require_user(user, admin_only=True)
    return repo.add_section(validate_section(data))


def update_section(user, section_id, data):
    require_user(user, admin_only=True)
    old = repo.get_section(section_id)
    if not old:
        raise ValueError("Lớp học phần không còn tồn tại.")
    values = validate_section(data, old)
    if old["enrollment_count"] and (values[2], values[3]) != (old["subject_id"], old["semester_id"]):
        raise ValueError("Lớp đã có sinh viên đăng ký, không thể đổi môn học hoặc học kỳ.")
    before = (old["section_code"], old["section_name"], old["subject_id"], old["semester_id"], old["lecturer_id"])
    if values == before:
        return 0
    if repo.update_section(section_id, values) != 1:
        raise ValueError("Không thể cập nhật. Dữ liệu đã thay đổi, hãy làm mới danh sách.")
    return 1


def delete_section(user, section_id):
    require_user(user, admin_only=True)
    old = repo.get_section(section_id)
    if not old:
        raise ValueError("Lớp học phần không còn tồn tại.")
    if old["enrollment_count"]:
        raise ValueError("Lớp học phần đang có sinh viên đăng ký, không thể xóa.")
    return repo.delete_section(section_id)


def list_enrollments(user, keyword=""):
    role = require_user(user)
    return repo.list_enrollments(keyword.strip(), None if role == "ADMIN" else user["user_id"])


def enrollment_options(user):
    require_user(user, admin_only=True)
    return repo.list_students(), repo.list_sections()


def validate_enrollment(data, original=None):
    student_id = _positive_id(data.get("student_id"), "sinh viên")
    section_id = _positive_id(data.get("section_id"), "lớp học phần")
    student = repo.get_student(student_id)
    if not student:
        raise ValueError("Sinh viên không tồn tại.")
    if not student["is_active"] and (original is None or student_id != original["student_id"]):
        raise ValueError("Không thể đăng ký cho sinh viên ngừng hoạt động.")
    if not repo.get_section(section_id):
        raise ValueError("Lớp học phần không tồn tại.")
    return student_id, section_id


def add_enrollment(user, data):
    require_user(user, admin_only=True)
    student_id, section_id = validate_enrollment(data)
    return repo.add_enrollment(student_id, section_id)


def update_enrollment(user, enrollment_id, data):
    require_user(user, admin_only=True)
    old = repo.get_enrollment(enrollment_id)
    if not old:
        raise ValueError("Đăng ký học phần không còn tồn tại.")
    if old["grade_id"] is not None:
        raise ValueError("Đăng ký đã có bản ghi điểm, không được chuyển sinh viên hoặc học phần.")
    student_id, section_id = validate_enrollment(data, old)
    if (student_id, section_id) == (old["student_id"], old["section_id"]):
        return 0
    if repo.update_enrollment(enrollment_id, student_id, section_id) != 1:
        raise ValueError("Không thể cập nhật. Dữ liệu đã thay đổi, hãy làm mới danh sách.")
    return 1


def delete_enrollment(user, enrollment_id):
    require_user(user, admin_only=True)
    old = repo.get_enrollment(enrollment_id)
    if not old:
        raise ValueError("Đăng ký học phần không còn tồn tại.")
    if old["grade_id"] is not None:
        raise ValueError("Đăng ký đã có bản ghi điểm, không thể xóa.")
    return repo.delete_enrollment(enrollment_id)
