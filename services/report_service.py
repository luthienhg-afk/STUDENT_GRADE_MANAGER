"""Thống kê theo đăng ký học phần và phân quyền xuất báo cáo."""
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from repositories import report_repository as repo
from repositories.academic_repository import list_sections as get_sections
from services.academic_service import require_user
from services.grade_service import classify

TWO_PLACES = Decimal("0.01")


def filter_options(user):
    role = require_user(user)
    sections = get_sections("", None if role == "ADMIN" else user["user_id"])
    return sections


def _label_options(sections, key, formatter):
    return {row[key]: formatter(row) for row in sections}


def _validate_filter(value, options, label):
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, int) or value not in options:
        raise ValueError(f"{label} không còn khả dụng. Vui lòng làm mới bộ lọc.")


def calculate_statistics(rows):
    """Chỉ tính trung bình/tỷ lệ đạt trên những đăng ký có điểm tổng kết."""
    total = len(rows)
    students = len({row["student_id"] for row in rows})
    scores = [Decimal(str(row["total_score"])) for row in rows if row["total_score"] is not None]
    distribution = {letter: 0 for letter in ("A", "B", "C", "D", "F")}
    for value in scores:
        letter, result = classify(value)
        distribution[letter] += 1
    completed = len(scores)
    failed = distribution["F"]
    passed = completed - failed
    return {
        "total": total,
        "students": students,
        "completed": completed,
        "pending": total - completed,
        "passed": passed,
        "failed": failed,
        "average": (sum(scores) / completed).quantize(TWO_PLACES, rounding=ROUND_HALF_UP) if completed else None,
        "maximum": max(scores) if completed else None,
        "minimum": min(scores) if completed else None,
        "pass_rate": (Decimal(passed) * 100 / completed).quantize(TWO_PLACES, rounding=ROUND_HALF_UP) if completed else None,
        "distribution": distribution,
    }


def build_report(user, semester_id=None, subject_id=None, section_id=None, keyword=""):
    role = require_user(user)
    lecturer_id = None if role == "ADMIN" else user["user_id"]
    available_sections = get_sections("", lecturer_id)
    semesters = _label_options(available_sections, "semester_id", lambda r:f'{r["semester_name"]} ({r["academic_year"]})')
    subjects = _label_options(available_sections, "subject_id", lambda r:f'{r["subject_code"]} - {r["subject_name"]}')
    sections = _label_options(available_sections, "section_id", lambda r:f'{r["section_code"]} - {r["section_name"]}')
    _validate_filter(semester_id, semesters, "Học kỳ")
    _validate_filter(subject_id, subjects, "Môn học")
    _validate_filter(section_id, sections, "Lớp học phần")
    if section_id is not None:
        chosen = next(row for row in available_sections if row["section_id"] == section_id)
        if ((semester_id is not None and chosen["semester_id"] != semester_id)
                or (subject_id is not None and chosen["subject_id"] != subject_id)):
            raise ValueError("Lớp học phần không khớp với bộ lọc.")
    keyword = keyword.strip()
    raw = repo.list_report_rows(semester_id, subject_id, section_id, keyword, lecturer_id)
    rows = []
    for raw_row in raw:
        row = dict(raw_row)
        letter, result = classify(row["total_score"])
        if row["grade_id"] is None:
            result = "Chưa nhập"
        row["grade_letter"] = letter
        row["result"] = result
        rows.append(row)
    return {
        "rows": rows,
        "stats": calculate_statistics(rows),
        "filters": {
            "Học kỳ": semesters.get(semester_id, "Tất cả"),
            "Môn học": subjects.get(subject_id, "Tất cả"),
            "Lớp học phần": sections.get(section_id, "Tất cả"),
            "Tìm kiếm": keyword or "Không lọc",
        },
        "generated_at": datetime.now(),
        "generated_by": user.get("username") or str(user["user_id"]),
    }


def export_excel(user, path, **filters):
    from utils.excel_export import write_excel
    report = build_report(user, **filters)
    write_excel(path, report)
    return report


def export_pdf(user, path, **filters):
    from utils.pdf_export import write_pdf
    report = build_report(user, **filters)
    write_pdf(path, report)
    return report
