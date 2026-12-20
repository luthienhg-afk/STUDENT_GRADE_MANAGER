"""Kiểm tra dữ liệu và quyền truy cập danh mục."""
import re
from datetime import date
from repositories import catalog_repository as repo


def require_reader(user):
    if user.get("role_name") not in ("ADMIN", "LECTURER"):
        raise PermissionError("Bạn không có quyền truy cập.")


def require_admin(user):
    if user.get("role_name") != "ADMIN":
        raise PermissionError("Chỉ quản trị viên được thay đổi dữ liệu.")


def list_items(user, kind, keyword=""):
    require_reader(user)
    return repo.list_items(kind, keyword.strip())


def validate_semester(data):
    name = data["semester_name"].strip()
    year = data["academic_year"].strip()

    if not name or len(name) > 50:
        raise ValueError("Tên học kỳ phải có từ 1 đến 50 ký tự.")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{4}", year):
        raise ValueError("Năm học có dạng YYYY-YYYY, ví dụ 2027-2028.")
    start_year, end_year = map(int, year.split("-"))
    if start_year < 1000 or end_year != start_year + 1:
        raise ValueError("Năm học phải gồm hai năm liên tiếp.")

    def parse_date(value):
        value = value.strip()
        if not value:
            return None
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Ngày phải có dạng YYYY-MM-DD.")
        try:
            result = date.fromisoformat(value)
        except ValueError:
            raise ValueError("Ngày không hợp lệ.") from None
        if result.year < 1000:
            raise ValueError("Năm của ngày phải từ 1000 trở lên.")
        return result

    start = parse_date(data["start_date"])
    end = parse_date(data["end_date"])

    if (start is None) != (end is None):
        raise ValueError("Nhập cả ngày bắt đầu và kết thúc, hoặc để trống cả hai.")
    if start is not None and end < start:
        raise ValueError("Ngày kết thúc không được trước ngày bắt đầu.")

    return name, year, start, end


def validate(kind, data):
    if kind == "semesters":
        return validate_semester(data)
    _, fields = repo.CATALOGS[kind]
    code = data[fields[0]].strip()
    name = data[fields[1]].strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", code):
        raise ValueError("Mã gồm 1–20 ký tự chữ, số, dấu gạch ngang hoặc gạch dưới.")
    if not name or len(name) > 100:
        raise ValueError("Tên phải có từ 1 đến 100 ký tự.")
    if kind == "classes":
        major = data["major"].strip()
        year = data["academic_year"].strip()
        if len(major) > 100:
            raise ValueError("Tên ngành tối đa 100 ký tự.")
        if year:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{4}", year):
                raise ValueError("Niên khóa có dạng YYYY-YYYY, ví dụ 2025-2029.")
            start, end = map(int, year.split("-"))
            if start < 1 or end <= start:
                raise ValueError("Năm kết thúc phải lớn hơn năm bắt đầu.")
        return code, name, major or None, year or None
    credits = data["credits"].strip()
    if not re.fullmatch(r"[0-9]{1,10}", credits) or not 1 <= int(credits) <= 2147483647:
        raise ValueError("Số tín chỉ phải là số nguyên dương hợp lệ.")
    description = data["description"].strip()
    if len(description) > 255:
        raise ValueError("Mô tả tối đa 255 ký tự.")
    return code, name, int(credits), description or None


def add_item(user, kind, data):
    require_admin(user)
    return repo.add_item(kind, validate(kind, data))


def update_item(user, kind, item_id, data):
    require_admin(user)
    return repo.update_item(kind, item_id, validate(kind, data))


def delete_item(user, kind, item_id):
    require_admin(user)
    return repo.delete_item(kind, item_id)
