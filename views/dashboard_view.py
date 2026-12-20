import customtkinter as ctk
from mysql.connector import Error
from config.database import fetch_one


class DashboardView(ctk.CTkFrame):
    def __init__(self, master, user, on_logout):
        super().__init__(master, fg_color="#F1F5F9")
        self.user = user
        self.on_logout = on_logout
        self.role = user["role_name"]
        self.pack(fill="both", expand=True)
        self.build_sidebar()
        self.build_content()
        self.show_home()

    # Thanh menu ben trai
    def build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self, width=220, corner_radius=0, fg_color="#17365D"
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar, text="STUDENT GRADE\nMANAGER",
            font=("Arial", 21, "bold"), text_color="white"
        ).pack(pady=(20, 8))

        role_text = "Quản trị viên" if self.role == "ADMIN" else "Giảng viên"
        ctk.CTkLabel(
            self.sidebar, text=role_text, text_color="#BFDBFE",
            font=("Arial", 14)
        ).pack(pady=(0, 15))

        # Nut dang xuat co dinh, menu co the cuon
        ctk.CTkButton(
            self.sidebar, text="Đăng xuất", height=36,
            fg_color="#DC2626", hover_color="#B91C1C",
            command=self.on_logout
        ).pack(side="bottom", fill="x", padx=15, pady=15)

        menu_frame = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        menu_frame.pack(fill="both", expand=True, padx=5)

        self.menu_items = [
            "Tổng quan", "Quản lý sinh viên", "Quản lý lớp học",
            "Quản lý môn học", "Quản lý học kỳ", "Quản lý học phần",
            "Đăng ký học phần", "Nhập điểm thi", "Thống kê & báo cáo"
        ]
        if self.role == "ADMIN":
            self.menu_items.append("Quản lý tài khoản")

        self.menu_items.append("Kết nối API")

        self.menu_buttons = {}
        for item in self.menu_items:
            button = ctk.CTkButton(
                menu_frame, text=item, height=36, anchor="w",
                font=("Arial", 13), fg_color="transparent",
                hover_color="#2563EB", text_color="white",
                command=lambda name=item: self.show_page(name)
            )
            button.pack(fill="x", padx=5, pady=2)
            self.menu_buttons[item] = button

    def set_active_menu(self, page_name):
        for name, button in self.menu_buttons.items():
            button.configure(fg_color="#2563EB" if name == page_name else "transparent")

    # Khu vuc noi dung
    def build_content(self):
        self.content = ctk.CTkFrame(self, fg_color="#F1F5F9", corner_radius=0)
        self.content.pack(side="right", fill="both", expand=True)

    def clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    # Thong ke theo vai tro
    def get_statistics(self):
        if self.role == "ADMIN":
            return fetch_one("""
                SELECT
                    (SELECT COUNT(*) FROM students) AS students,
                    (SELECT COUNT(*) FROM subjects) AS subjects,
                    (SELECT COUNT(*) FROM course_sections) AS sections,
                    (SELECT COUNT(*) FROM grades
                     WHERE total_score IS NOT NULL) AS grades
            """)

        return fetch_one("""
            SELECT
                COUNT(DISTINCT e.student_id) AS students,
                COUNT(DISTINCT cs.subject_id) AS subjects,
                COUNT(DISTINCT cs.section_id) AS sections,
                COUNT(DISTINCT CASE WHEN g.total_score IS NOT NULL
                                    THEN g.grade_id END) AS grades
            FROM course_sections cs
            LEFT JOIN enrollments e ON cs.section_id = e.section_id
            LEFT JOIN grades g ON e.enrollment_id = g.enrollment_id
            WHERE cs.lecturer_id = %s
        """, (self.user["user_id"],))

    def show_home(self):
        self.clear_content()
        self.set_active_menu("Tổng quan")

        ctk.CTkLabel(
            self.content, text="Tổng quan", font=("Arial", 30, "bold"),
            text_color="#17365D"
        ).pack(anchor="w", padx=25, pady=(25, 5))
        ctk.CTkLabel(
            self.content, text=f"Xin chào, {self.user['full_name']}",
            font=("Arial", 16), text_color="#64748B"
        ).pack(anchor="w", padx=25, pady=(0, 20))

        try:
            stats = self.get_statistics()
        except Error:
            ctk.CTkLabel(
                self.content, text="Không thể tải dữ liệu từ MySQL.",
                text_color="#DC2626"
            ).pack(pady=20)
            ctk.CTkButton(self.content, text="Thử lại", command=self.show_home).pack()
            return

        cards_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        cards_frame.pack(fill="x", padx=20)
        cards_frame.grid_columnconfigure(0, weight=1)
        cards_frame.grid_columnconfigure(1, weight=1)

        statistics = [
            ("Sinh viên", stats["students"], "#2563EB"),
            ("Môn học", stats["subjects"], "#0D9488"),
            ("Lớp học phần", stats["sections"], "#7C3AED"),
            ("Điểm đã hoàn thành", stats["grades"], "#D97706")
        ]
        for i, (title, value, color) in enumerate(statistics):
            self.create_card(cards_frame, title, value, color, i // 2, i % 2)

        info_frame = ctk.CTkFrame(self.content, fg_color="white", corner_radius=12)
        info_frame.pack(fill="x", padx=25, pady=20)
        ctk.CTkLabel(
            info_frame, text="HỆ THỐNG QUẢN LÝ ĐIỂM THI",
            font=("Arial", 18, "bold"), text_color="#17365D"
        ).pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(
            info_frame, text="Chọn chức năng tại menu bên trái.", text_color="#64748B"
        ).pack(anchor="w", padx=20)
        ctk.CTkLabel(
            info_frame, text="Đã kết nối cơ sở dữ liệu MySQL", text_color="#16A34A"
        ).pack(anchor="w", padx=20, pady=15)

    def create_card(self, parent, title, value, color, row, column):
        card = ctk.CTkFrame(parent, height=120, fg_color="white", corner_radius=12)
        card.grid(row=row, column=column, sticky="nsew", padx=5, pady=5)
        card.pack_propagate(False)
        ctk.CTkLabel(
            card, text=title, font=("Arial", 15), text_color="#64748B"
        ).pack(anchor="w", padx=20, pady=(15, 0))
        ctk.CTkLabel(
            card, text=str(value), font=("Arial", 36, "bold"), text_color=color
        ).pack(anchor="w", padx=20, pady=5)

    # Phuong thuc chuyen trang: phai nam ben trong class DashboardView
    def show_page(self, page_name):
        if page_name not in self.menu_items:
            return
        if page_name == "Tổng quan":
            self.show_home()
            return

        self.clear_content()
        self.set_active_menu(page_name)

        if page_name == "Quản lý sinh viên":
            from views.student_view import StudentView
            StudentView(self.content, self.user)
            return

        if page_name == "Quản lý lớp học":
            from views.class_view import ClassView
            ClassView(self.content, self.user)
            return

        if page_name == "Quản lý môn học":
            from views.subject_view import SubjectView
            SubjectView(self.content, self.user)
            return

        if page_name == "Quản lý học kỳ":
            from views.semester_view import SemesterView
            SemesterView(self.content, self.user)
            return

        if page_name == "Quản lý học phần":
            from views.section_view import SectionView
            SectionView(self.content, self.user)
            return

        if page_name == "Đăng ký học phần":
            from views.enrollment_view import EnrollmentView
            EnrollmentView(self.content, self.user)
            return

        if page_name == "Nhập điểm thi":
            from views.grade_view import GradeView
            GradeView(self.content, self.user)
            return

        if page_name == "Thống kê & báo cáo":
            from views.statistics_view import StatisticsView
            StatisticsView(self.content, self.user)
            return

        if page_name == "Kết nối API":
            from views.api_view import ApiView
            ApiView(self.content, self.user)
            return

        if page_name == "Quản lý tài khoản":
            if self.role != "ADMIN":
                return
            from views.user_view import UserView
            UserView(self.content, self.user)
            return

        ctk.CTkLabel(
            self.content, text=page_name, font=("Arial", 28, "bold"),
            text_color="#17365D"
        ).pack(anchor="w", padx=25, pady=25)
        ctk.CTkLabel(
            self.content, text="Chức năng đang được xây dựng.",
            font=("Arial", 16), text_color="#64748B"
        ).pack(pady=50)
