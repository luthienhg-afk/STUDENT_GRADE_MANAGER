"""Nghiep vu nhap diem va tinh diem du kien (MySQL la nguon chinh)."""
import re
from decimal import Decimal, ROUND_HALF_UP
from repositories import grade_repository as repo
from services.academic_service import require_user, list_sections

SCORE_FIELDS = ("attendance_score", "midterm_score", "final_score")
WEIGHTS = (Decimal("0.10"), Decimal("0.30"), Decimal("0.60"))
PASS_SCORE = Decimal("4.00")
TWO_PLACES = Decimal("0.01")


def list_grade_sections(user):
    return list_sections(user)


def _validate_id(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"Vui lòng chọn {label} hợp lệ.")
    return value


def list_grades(user, section_id, keyword=""):
    role = require_user(user)
    section_id = _validate_id(section_id, "lớp học phần")
    section = repo.get_section_scope(section_id)
    if not section:
        raise ValueError("Lớp học phần không còn tồn tại.")
    if role == "LECTURER" and section["lecturer_id"] != user["user_id"]:
        raise PermissionError("Bạn chỉ được xem điểm của lớp học phần được phân công.")
    return repo.list_grade_rows(section_id, keyword.strip(), None if role == "ADMIN" else user["user_id"])


def parse_score(raw):
    """None/empty => NULL; 0 is an actual grade. Up to two decimals."""
    if raw is None:
        return None
    value = str(raw).strip()
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,2}(?:[.,][0-9]{1,2})?", value):
        raise ValueError("Điểm phải là số từ 0 đến 10, tối đa 2 chữ số thập phân.")
    score = Decimal(value.replace(",", "."))
    if not Decimal("0") <= score <= Decimal("10"):
        raise ValueError("Điểm phải nằm trong khoảng từ 0 đến 10.")
    return score.quantize(TWO_PLACES)


def calculate_total(attendance, midterm, final):
    scores = tuple(parse_score(value) for value in (attendance, midterm, final))
    if any(value is None for value in scores):
        return None
    return sum(score * weight for score, weight in zip(scores, WEIGHTS)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def classify(total):
    if total is None:
        return "—", "Chưa đủ điểm"
    total = Decimal(str(total))
    if total >= Decimal("8.5"):
        return "A", "Đạt"
    if total >= Decimal("7"):
        return "B", "Đạt"
    if total >= Decimal("5.5"):
        return "C", "Đạt"
    if total >= PASS_SCORE:
        return "D", "Đạt"
    return "F", "Không đạt"


def validate_grade(data):
    labels = ("Chuyên cần", "Giữa kỳ", "Cuối kỳ")
    scores = []
    for field, label in zip(SCORE_FIELDS, labels):
        try:
            scores.append(parse_score(data.get(field)))
        except ValueError as exc:
            raise ValueError(f"{label}: {exc}") from None
    note = (data.get("note") or "").strip()
    if len(note) > 255:
        raise ValueError("Ghi chú tối đa 255 ký tự.")
    if all(score is None for score in scores) and not note:
        raise ValueError("Hãy nhập ít nhất một điểm hoặc ghi chú. Nếu cần xóa bản ghi, liên hệ Admin.")
    return (*scores, note or None)


def save_grade(user, enrollment_id, data):
    role = require_user(user)
    enrollment_id = _validate_id(enrollment_id, "sinh viên đăng ký học phần")
    values = validate_grade(data)
    return repo.save_grade(user["user_id"], role, enrollment_id, values)


def delete_grade(user, enrollment_id):
    role = require_user(user, admin_only=True)
    enrollment_id = _validate_id(enrollment_id, "sinh viên đăng ký học phần")
    return repo.delete_grade(user["user_id"], role, enrollment_id)
