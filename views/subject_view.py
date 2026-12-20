from views.catalog_view import CatalogView


class SubjectView(CatalogView):
    def __init__(self, master, user):
        super().__init__(master, user, "subjects", "Quản lý môn học", "môn học", "subject_id", [
            ("subject_code", "Mã môn", 120),
            ("subject_name", "Tên môn học", 260),
            ("credits", "Số tín chỉ", 100),
            ("description", "Mô tả", 220),
        ])
