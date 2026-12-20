"""Quan ly lop hoc phan."""
from views.academic_view import AcademicCrudView
from services import academic_service as service


class SectionView(AcademicCrudView):
    title_text = "Quản lý học phần"
    singular = "lớp học phần"
    primary_key = "section_id"
    search_hint = "Tìm mã học phần, môn học, học kỳ hoặc giảng viên..."
    duplicate_message = "Mã lớp học phần đã tồn tại."
    columns = (
        ("code", "Mã học phần", 105),
        ("name", "Tên học phần", 180),
        ("subject", "Môn học", 160),
        ("semester", "Học kỳ / Năm học", 165),
        ("lecturer", "Giảng viên", 175),
        ("count", "Số sinh viên", 90),
    )

    def read_rows(self, keyword):
        return service.list_sections(self.user, keyword)

    def display_values(self, row):
        return (row["section_code"], row["section_name"], row["subject_name"],
                f'{row["semester_name"]} ({row["academic_year"]})',
                f'{row["lecturer_name"]} ({row["lecturer_username"]})' if row["lecturer_id"] is not None else "Chưa phân công",
                row["enrollment_count"])

    def form_fields(self, row):
        subjects, semesters, lecturers = service.section_options(self.user)
        if not subjects or not semesters:
            raise ValueError("Cần tạo môn học và học kỳ trước khi tạo lớp học phần.")
        subject_map = {"— Chọn môn học —": None}
        subject_map.update({f'{item["subject_code"]} - {item["subject_name"]}': item["subject_id"] for item in subjects})
        semester_map = {"— Chọn học kỳ —": None}
        semester_map.update({f'{item["semester_name"]} ({item["academic_year"]})': item["semester_id"] for item in semesters})
        lecturer_map = {"Chưa phân công": None}
        current_lecturer = row.get("lecturer_id") if row else None
        for item in lecturers:
            if item["is_active"] or item["user_id"] == current_lecturer:
                label = f'{item["username"]} - {item["full_name"]}'
                if not item["is_active"]:
                    label += " (Đã khóa)"
                lecturer_map[label] = item["user_id"]
        return [
            ("section_code", "Mã lớp học phần (*)", None),
            ("section_name", "Tên lớp học phần (*)", None),
            ("subject_id", "Môn học (*)", subject_map),
            ("semester_id", "Học kỳ (*)", semester_map),
            ("lecturer_id", "Giảng viên phụ trách", lecturer_map),
        ]

    def add_record(self, data):
        return service.add_section(self.user, data)

    def update_record(self, record_id, data):
        return service.update_section(self.user, record_id, data)

    def delete_record(self, record_id):
        return service.delete_section(self.user, record_id)

    def record_label(self, row):
        return f'lớp học phần {row["section_code"]}'
