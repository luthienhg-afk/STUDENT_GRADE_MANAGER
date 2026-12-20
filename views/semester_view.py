"""Quan ly hoc ky: su dung lai giao dien CRUD chung."""
from views.catalog_view import CatalogView


class SemesterView(CatalogView):
    def __init__(self, master, user):
        super().__init__(
            master, user, "semesters", "Quản lý học kỳ", "học kỳ", "semester_id",
            [
                ("semester_name", "Tên học kỳ", 180),
                ("academic_year", "Năm học (YYYY-YYYY)", 170),
                ("start_date", "Ngày bắt đầu (YYYY-MM-DD)", 210),
                ("end_date", "Ngày kết thúc (YYYY-MM-DD)", 210),
            ]
        )
