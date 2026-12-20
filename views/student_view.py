import customtkinter as ctk

from tkinter import ttk, messagebox
from mysql.connector import Error
from services import student_service as service


class StudentView(ctk.CTkFrame):

    def __init__(self, master, user):
        super().__init__(
            master,
            fg_color="#F1F5F9"
        )

        self.user = user
        self.is_admin = user["role_name"] == "ADMIN"
        self.students = {}

        self.pack(fill="both", expand=True)

        self.build_ui()
        self.load_data()

    # ==================================
    # GIAO DIEN
    # ==================================

    def build_ui(self):

        ctk.CTkLabel(
            self,
            text="Quản lý sinh viên",
            font=("Arial", 28, "bold"),
            text_color="#17365D"
        ).pack(anchor="w", padx=20, pady=(20, 5))

        ctk.CTkLabel(
            self,
            text="Quản lý thông tin sinh viên trong hệ thống",
            text_color="#64748B"
        ).pack(anchor="w", padx=20)

        # KHU VUC TIM KIEM

        search_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        search_frame.pack(
            fill="x",
            padx=20,
            pady=15
        )

        self.search_entry = ctk.CTkEntry(
            search_frame,
            height=38,
            placeholder_text="Tìm mã, tên hoặc lớp sinh viên..."
        )

        self.search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 10)
        )

        ctk.CTkButton(
            search_frame,
            text="Tìm kiếm",
            width=100,
            command=self.load_data
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            search_frame,
            text="Làm mới",
            width=90,
            fg_color="#64748B",
            command=self.refresh
        ).pack(side="left", padx=5)

        self.search_entry.bind(
            "<Return>",
            lambda event: self.load_data()
        )

        # CAC NUT CHUC NANG

        if self.is_admin:

            button_frame = ctk.CTkFrame(
                self,
                fg_color="transparent"
            )

            button_frame.pack(
                fill="x",
                padx=20,
                pady=(0, 15)
            )

            ctk.CTkButton(
                button_frame,
                text="+ Thêm sinh viên",
                fg_color="#16A34A",
                hover_color="#15803D",
                command=self.add_student
            ).pack(side="left", padx=(0, 10))

            ctk.CTkButton(
                button_frame,
                text="Sửa",
                width=90,
                command=self.edit_student
            ).pack(side="left", padx=5)

            ctk.CTkButton(
                button_frame,
                text="Xóa",
                width=90,
                fg_color="#DC2626",
                hover_color="#B91C1C",
                command=self.delete_student
            ).pack(side="left", padx=5)

        # BANG DU LIEU

        table_frame = ctk.CTkFrame(
            self,
            fg_color="white"
        )

        table_frame.pack(
            fill="both",
            expand=True,
            padx=20
        )

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        columns = (
            "code",
            "name",
            "gender",
            "class",
            "email",
            "status"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        headings = [
            ("code", "Mã sinh viên", 110),
            ("name", "Họ và tên", 190),
            ("gender", "Giới tính", 85),
            ("class", "Lớp", 90),
            ("email", "Email", 200),
            ("status", "Trạng thái", 110)
        ]

        for key, title, width in headings:

            self.tree.heading(key, text=title)

            self.tree.column(
                key,
                width=width,
                minwidth=65,
                anchor="center"
            )

        self.tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        horizontal = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree.xview
        )

        horizontal.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set,
            xscrollcommand=horizontal.set
        )

        if self.is_admin:

            self.tree.bind(
                "<Double-1>",
                lambda event: self.edit_student()
            )

        self.total_label = ctk.CTkLabel(
            self,
            text="Tổng số sinh viên: 0"
        )

        self.total_label.pack(
            anchor="w",
            padx=20,
            pady=10
        )

    # ==================================
    # TAI DU LIEU
    # ==================================

    def load_data(self):

        try:

            rows = service.get_students(
                self.user,
                self.search_entry.get()
            )

        except (Error, PermissionError) as e:

            messagebox.showerror("Lỗi", str(e))
            return

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.students.clear()

        for student in rows:

            student_id = str(student["student_id"])

            self.students[student_id] = student

            self.tree.insert(
                "",
                "end",
                iid=student_id,
                values=(
                    student["student_code"],
                    student["full_name"],
                    student["gender"] or "",
                    student["class_code"],
                    student["email"] or "",
                    "Hoạt động"
                    if student["is_active"]
                    else "Ngừng hoạt động"
                )
            )

        self.total_label.configure(
            text=f"Tổng số sinh viên: {len(rows)}"
        )

    def refresh(self):

        self.search_entry.delete(0, "end")
        self.load_data()

    def get_selected(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "Thông báo",
                "Vui lòng chọn một sinh viên."
            )

            return None

        return self.students[selected[0]]

    # ==================================
    # THEM SINH VIEN
    # ==================================

    def add_student(self):

        if not self.is_admin:
            return

        self.open_form()

    # ==================================
    # SUA SINH VIEN
    # ==================================

    def edit_student(self):

        if not self.is_admin:
            return

        student = self.get_selected()

        if student:
            self.open_form(student)

    # ==================================
    # FORM THEM / SUA
    # ==================================

    def open_form(self, student=None):

        try:
            classes = service.get_classes(self.user)

        except (Error, PermissionError) as e:

            messagebox.showerror("Lỗi", str(e))
            return

        if not classes:

            messagebox.showwarning(
                "Thông báo",
                "Cần tạo lớp sinh viên trước."
            )

            return

        original = student or {}

        dialog = ctk.CTkToplevel(self)

        dialog.title(
            "Sửa sinh viên"
            if student
            else "Thêm sinh viên"
        )

        dialog.geometry("520x600")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        form = ctk.CTkScrollableFrame(dialog)

        form.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15
        )

        fields = [
            ("student_code", "Mã sinh viên (*)"),
            ("full_name", "Họ và tên (*)"),
            ("date_of_birth", "Ngày sinh (YYYY-MM-DD)"),
            ("email", "Email"),
            ("phone", "Số điện thoại"),
            ("address", "Địa chỉ")
        ]

        entries = {}

        for key, title in fields:

            ctk.CTkLabel(
                form,
                text=title
            ).pack(anchor="w", pady=(8, 3))

            entry = ctk.CTkEntry(
                form,
                height=35
            )

            entry.pack(fill="x")

            value = original.get(key)

            if value is not None:
                entry.insert(0, str(value))

            entries[key] = entry

        # GIOI TINH

        ctk.CTkLabel(
            form,
            text="Giới tính"
        ).pack(anchor="w", pady=(8, 3))

        gender_box = ctk.CTkComboBox(
            form,
            values=["", "Nam", "Nữ", "Khác"],
            state="readonly"
        )

        gender_box.pack(fill="x")

        gender_box.set(
            original.get("gender") or ""
        )

        # LOP SINH VIEN

        class_map = {
            f"{c['class_code']} - {c['class_name']}":
            c["class_id"]
            for c in classes
        }

        ctk.CTkLabel(
            form,
            text="Lớp sinh viên (*)"
        ).pack(anchor="w", pady=(8, 3))

        class_box = ctk.CTkComboBox(
            form,
            values=list(class_map.keys()),
            state="readonly"
        )

        class_box.pack(fill="x")

        if student:

            for label, class_id in class_map.items():

                if class_id == student["class_id"]:
                    class_box.set(label)
                    break

        else:
            class_box.set("")

        # TRANG THAI

        active_box = ctk.CTkCheckBox(
            form,
            text="Đang hoạt động"
        )

        active_box.pack(
            anchor="w",
            pady=15
        )

        if original.get("is_active", True):
            active_box.select()

        # LUU DU LIEU

        def save():

            data = {
                key: entry.get()
                for key, entry in entries.items()
            }

            data["gender"] = gender_box.get()

            data["class_id"] = class_map.get(
                class_box.get()
            )

            data["is_active"] = bool(
                active_box.get()
            )

            try:

                if student:

                    service.update_student(
                        self.user,
                        student["student_id"],
                        data
                    )

                else:

                    service.add_student(
                        self.user,
                        data
                    )

            except (ValueError, PermissionError) as e:

                messagebox.showwarning(
                    "Thông báo",
                    str(e),
                    parent=dialog
                )

                return

            except Error as e:

                message = (
                    "Mã sinh viên hoặc email đã tồn tại."
                    if e.errno == 1062
                    else str(e)
                )

                messagebox.showerror(
                    "Lỗi",
                    message,
                    parent=dialog
                )

                return

            dialog.destroy()

            self.refresh()

            messagebox.showinfo(
                "Thành công",
                "Đã lưu thông tin sinh viên."
            )

        ctk.CTkButton(
            dialog,
            text="Lưu thông tin",
            height=38,
            fg_color="#16A34A",
            command=save
        ).pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkButton(
            dialog,
            text="Hủy",
            fg_color="#64748B",
            command=dialog.destroy
        ).pack(fill="x", padx=20, pady=(0, 15))

    # ==================================
    # XOA SINH VIEN
    # ==================================

    def delete_student(self):

        if not self.is_admin:
            return

        student = self.get_selected()

        if not student:
            return

        confirm = messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có muốn xóa sinh viên "
            f"{student['full_name']} không?"
        )

        if not confirm:
            return

        try:

            service.delete_student(
                self.user,
                student["student_id"]
            )

        except Error as e:

            message = (
                "Sinh viên đã có dữ liệu học phần. "
                "Không thể xóa. Bạn có thể chuyển "
                "sang trạng thái ngừng hoạt động."
                if e.errno == 1451
                else str(e)
            )

            messagebox.showerror("Lỗi", message)
            return

        except PermissionError as e:

            messagebox.showerror("Lỗi", str(e))
            return

        self.refresh()

        messagebox.showinfo(
            "Thành công",
            "Đã xóa sinh viên."
        )