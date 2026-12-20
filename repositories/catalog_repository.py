"""Truy cập dữ liệu danh mục lớp và môn học."""
from config.database import fetch_all, execute_query

# Chỉ dùng tên bảng/cột cố định trong mã nguồn, không lấy từ ô nhập liệu.
CATALOGS = {
    "semesters": ("semester_id", ("semester_name", "academic_year", "start_date", "end_date")),
    "classes": ("class_id", ("class_code", "class_name", "major", "academic_year")),
    "subjects": ("subject_id", ("subject_code", "subject_name", "credits", "description")),
}


def list_items(kind, keyword=""):
    pk, fields = CATALOGS[kind]
    code, name = fields[:2]
    query = f"SELECT {pk}, {', '.join(fields)} FROM {kind} WHERE {code} LIKE %s OR {name} LIKE %s ORDER BY {code}"
    pattern = f"%{keyword}%"
    return fetch_all(query, (pattern, pattern))


def add_item(kind, values):
    _, fields = CATALOGS[kind]
    placeholders = ", ".join(["%s"] * len(fields))
    return execute_query(f"INSERT INTO {kind} ({', '.join(fields)}) VALUES ({placeholders})", values)


def update_item(kind, item_id, values):
    pk, fields = CATALOGS[kind]
    assignments = ", ".join(f"{field} = %s" for field in fields)
    return execute_query(f"UPDATE {kind} SET {assignments} WHERE {pk} = %s", (*values, item_id))


def delete_item(kind, item_id):
    pk, _ = CATALOGS[kind]
    return execute_query(f"DELETE FROM {kind} WHERE {pk} = %s", (item_id,))
