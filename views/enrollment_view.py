"""Quan ly dang ky hoc phan."""
from views.academic_view import AcademicCrudView
from services import academic_service as service


class EnrollmentView(AcademicCrudView):
    title_text = "Đăng ký học phần"
    singular = "đăng ký học phần"
    primary_key = "enrollment_id"
    search_hint = "Tìm sinh viên, lớp học phần, môn học hoặc học kỳ..."
    duplicate_message = "Sinh viên đã được đăng ký vào lớp học phần này."
    columns = (
        ("student", "Mã SV", 100),
        ("name", "Họ và tên", 160),
        ("section", "Mã học phần", 115),
        ("subject", "Môn học", 145),
        ("semester", "Học kỳ / Năm học", 160),
        ("date", "Ngày đăng ký", 115),
        ("grade", "Điểm", 125),
    )

    def read_rows(self, keyword):
        return service.list_enrollments(self.user, keyword)

    def display_values(self, row):
        return (row["student_code"], row["full_name"], row["section_code"],
                row["subject_name"], f'{row["semester_name"]} ({row["academic_year"]})',
                str(row["enrollment_date"])[:10] if row["enrollment_date"] else "",
                "Có bản ghi điểm" if row["grade_id"] is not None else "Chưa nhập")

    def check_edit(self, row):
        if row is not None and row["grade_id"] is not None:
            raise ValueError("Đăng ký đã có bản ghi điểm, không thể sửa.")

    def form_fields(self, row):
        students, sections = service.enrollment_options(self.user)
        current_student = row.get("student_id") if row else None
        student_map = {"— Chọn sinh viên —": None}
        for item in students:
            if item["is_active"] or item["student_id"] == current_student:
                label = f'{item["student_code"]} - {item["full_name"]}'
                if not item["is_active"]:
                    label += " (Ngừng hoạt động)"
                student_map[label] = item["student_id"]
        if len(student_map) == 1 or not sections:
            raise ValueError("Cần có sinh viên đang hoạt động và lớp học phần.")
        section_map = {"— Chọn lớp học phần —": None}
        section_map.update({
            f'{item["section_code"]} - {item["section_name"]} ({item["semester_name"]}, {item["academic_year"]})': item["section_id"]
            for item in sections
        })
        return [
            ("student_id", "Sinh viên (*)", student_map),
            ("section_id", "Lớp học phần (*)", section_map),
        ]

    def add_record(self, data):
        return service.add_enrollment(self.user, data)

    def update_record(self, record_id, data):
        return service.update_enrollment(self.user, record_id, data)

    def delete_record(self, record_id):
        return service.delete_enrollment(self.user, record_id)

    def record_label(self, row):
        return f'đăng ký của {row["student_code"]} trong {row["section_code"]}'
