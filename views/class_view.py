from views.catalog_view import CatalogView


class ClassView(CatalogView):
    def __init__(self, master, user):
        super().__init__(master, user, "classes", "Quản lý lớp học", "lớp", "class_id", [
            ("class_code", "Mã lớp", 120),
            ("class_name", "Tên lớp", 240),
            ("major", "Ngành học", 210),
            ("academic_year", "Niên khóa", 120),
        ])
