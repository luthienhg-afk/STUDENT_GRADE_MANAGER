"""Giao dien nhap diem theo lop hoc phan."""
import customtkinter as ctk
from tkinter import ttk, messagebox, StringVar
from mysql.connector import Error
from services import grade_service as service


class GradeView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color="#F1F5F9")
        self.user = user
        self.is_admin = user["role_name"] == "ADMIN"
        self.sections = {}
        self.rows = {}
        self.pack(fill="both", expand=True)
        self.build_ui()
        self.refresh()

    def build_ui(self):
        ctk.CTkLabel(self, text="Nhập điểm thi", font=("Arial", 28, "bold"),
                     text_color="#17365D").pack(anchor="w", padx=20, pady=(20, 4))
        ctk.CTkLabel(self, text="Chuyên cần 10%  •  Giữa kỳ 30%  •  Cuối kỳ 60%",
                     text_color="#64748B").pack(anchor="w", padx=20, pady=(0, 12))

        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(filters, text="Lớp học phần", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 4))
        self.section_box = ctk.CTkComboBox(filters, values=["Đang tải..."], state="readonly", height=38,
                                          command=lambda selected: self.load_data())
        self.section_box.pack(fill="x", pady=(0, 10))
        search_bar = ctk.CTkFrame(filters, fg_color="transparent")
        search_bar.pack(fill="x")
        self.search = ctk.CTkEntry(search_bar, height=36, placeholder_text="Tìm mã sinh viên, họ tên hoặc lớp...")
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search.bind("<Return>", lambda event: self.load_data())
        ctk.CTkButton(search_bar, text="Tìm kiếm", width=90, command=self.load_data).pack(side="left", padx=4)
        ctk.CTkButton(search_bar, text="Làm mới", width=90, fg_color="#64748B", command=self.refresh).pack(side="left", padx=4)

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 12))
        self.edit_button = ctk.CTkButton(actions, text="Nhập / sửa điểm", fg_color="#2563EB",
                                         command=self.open_form, state="disabled")
        self.edit_button.pack(side="left", padx=(0, 8))
        self.delete_button = None
        if self.is_admin:
            self.delete_button = ctk.CTkButton(actions, text="Xóa điểm", width=100, fg_color="#DC2626",
                                               hover_color="#B91C1C", state="disabled", command=self.delete_grade)
            self.delete_button.pack(side="left", padx=4)

        table = ctk.CTkFrame(self, fg_color="white")
        table.pack(fill="both", expand=True, padx=20)
        table.grid_rowconfigure(0, weight=1)
        table.grid_columnconfigure(0, weight=1)
        columns = [
            ("code", "Mã SV", 100), ("name", "Họ và tên", 185),
            ("class", "Lớp", 90), ("cc", "CC (10%)", 80),
            ("gk", "GK (30%)", 80), ("ck", "CK (60%)", 80),
            ("total", "Tổng kết", 85), ("letter", "Điểm chữ", 75),
            ("result", "Kết quả", 115), ("note", "Ghi chú", 200),
        ]
        self.tree = ttk.Treeview(table, columns=[col[0] for col in columns], show="headings", selectmode="browse")
        for key, title, width in columns:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, minwidth=65, stretch=False, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        vbar.grid(row=0, column=1, sticky="ns")
        hbar = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        hbar.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        self.tree.tag_configure("passed", foreground="#15803D")
        self.tree.tag_configure("failed", foreground="#B91C1C")
        self.tree.tag_configure("pending", foreground="#64748B")
        self.tree.bind("<<TreeviewSelect>>", lambda event: self.update_actions())
        self.tree.bind("<Double-1>", lambda event: self.open_form() if self.tree.identify_row(event.y) else None)
        self.summary = ctk.CTkLabel(self, text="Chưa có dữ liệu", text_color="#475569")
        self.summary.pack(anchor="w", padx=20, pady=12)

    def handle_error(self, exc, parent=None):
        if isinstance(exc, Error):
            msg = "Không thể thực hiện thao tác với MySQL. Hãy kiểm tra kết nối và thử lại."
            if exc.errno in (3819, 1264):
                msg = "Điểm không hợp lệ theo ràng buộc cơ sở dữ liệu."
            messagebox.showerror("Lỗi", msg, parent=parent or self)
        else:
            messagebox.showwarning("Thông báo", str(exc), parent=parent or self)

    def clear_rows(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.rows.clear()
        self.update_actions()

    def section_id(self):
        return self.sections.get(self.section_box.get())

    def refresh(self):
        previous = self.section_id()
        self.search.delete(0, "end")
        try:
            sections = service.list_grade_sections(self.user)
        except (Error, PermissionError, ValueError) as exc:
            self.sections.clear()
            self.section_box.configure(values=["Không tải được lớp học phần"], state="disabled")
            self.section_box.set("Không tải được lớp học phần")
            self.clear_rows()
            self.summary.configure(text="Không tải được dữ liệu")
            self.handle_error(exc)
            return
        self.sections = {
            f'{row["section_code"]} - {row["section_name"]} | {row["semester_name"]} ({row["academic_year"]})': row["section_id"]
            for row in sections
        }
        if not self.sections:
            self.section_box.configure(values=["Không có lớp học phần"], state="disabled")
            self.section_box.set("Không có lớp học phần")
            self.clear_rows()
            self.summary.configure(text="Không có lớp học phần được phép truy cập.")
            return
        self.section_box.configure(values=list(self.sections), state="readonly")
        chosen = next((label for label, value in self.sections.items() if value == previous), next(iter(self.sections)))
        self.section_box.set(chosen)
        self.load_data()

    @staticmethod
    def score_text(value):
        return "—" if value is None else f"{value:.2f}"

    def load_data(self):
        section_id = self.section_id()
        self.clear_rows()
        if section_id is None:
            return
        try:
            rows = service.list_grades(self.user, section_id, self.search.get())
        except (Error, ValueError, PermissionError) as exc:
            self.summary.configure(text="Không tải được dữ liệu")
            self.handle_error(exc)
            return
        passed = failed = 0
        for row in rows:
            iid = str(row["enrollment_id"])
            self.rows[iid] = row
            letter, result = service.classify(row["total_score"])
            if row["grade_id"] is None:
                result = "Chưa nhập"
            if result == "Đạt":
                passed += 1
            elif result == "Không đạt":
                failed += 1
            self.tree.insert("", "end", iid=iid, values=(
                row["student_code"], row["full_name"], row["class_code"],
                *(self.score_text(row[key]) for key in service.SCORE_FIELDS),
                self.score_text(row["total_score"]), letter, result, row["note"] or "",
            ), tags=("passed" if result == "Đạt" else "failed" if result == "Không đạt" else "pending",))
        completed = passed + failed
        self.summary.configure(text=(f"Số kết quả: {len(rows)}  |  Hoàn thành: {completed}  |  "
                                     f"Đạt: {passed}  |  Không đạt: {failed}  |  Chưa đủ điểm: {len(rows)-completed}"))
        self.update_actions()

    def selected(self):
        selected = self.tree.selection()
        return self.rows.get(selected[0]) if selected else None

    def update_actions(self):
        row = self.selected()
        self.edit_button.configure(state="normal" if row else "disabled")
        if self.delete_button:
            self.delete_button.configure(state="normal" if row and row["grade_id"] is not None else "disabled")

    def open_form(self):
        row = self.selected()
        if row is None:
            messagebox.showwarning("Thông báo", "Vui lòng chọn một sinh viên.", parent=self)
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title("Nhập / sửa điểm")
        dialog.geometry("540x650")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        form = ctk.CTkScrollableFrame(dialog)
        form.pack(fill="both", expand=True, padx=16, pady=12)
        ctk.CTkLabel(form, text=f'{row["student_code"]} - {row["full_name"]}',
                     font=("Arial", 19, "bold"), wraplength=440).pack(anchor="w", pady=(4, 8))
        ctk.CTkLabel(form, text="Điểm từ 0 đến 10; để trống nếu chưa có điểm.",
                     text_color="#64748B", wraplength=440, justify="left").pack(anchor="w")
        variables = {}
        for key, label in zip(service.SCORE_FIELDS, ("Chuyên cần (10%)", "Giữa kỳ (30%)", "Cuối kỳ (60%)")):
            ctk.CTkLabel(form, text=label).pack(anchor="w", pady=(12, 4))
            value = "" if row[key] is None else f"{row[key]:.2f}"
            var = StringVar(master=dialog, value=value)
            ctk.CTkEntry(form, textvariable=var, height=36).pack(fill="x")
            variables[key] = var

        preview = ctk.CTkLabel(form, text="", font=("Arial", 18, "bold"), text_color="#17365D", wraplength=440)
        preview.pack(anchor="w", pady=(16, 4))

        def update_preview(*args):
            try:
                total = service.calculate_total(*(variables[key].get() for key in service.SCORE_FIELDS))
            except ValueError:
                preview.configure(text="Kiểm tra định dạng hoặc phạm vi điểm", text_color="#DC2626")
                return
            if total is None:
                preview.configure(text="Tổng kết dự kiến: Chưa đủ điểm", text_color="#64748B")
                return
            letter, result = service.classify(total)
            preview.configure(text=f"Tổng kết dự kiến: {total:.2f}  |  {letter}  |  {result}",
                              text_color="#15803D" if result == "Đạt" else "#B91C1C")

        for var in variables.values():
            var.trace_add("write", update_preview)
        update_preview()
        ctk.CTkLabel(form, text="Ghi chú (tối đa 255 ký tự)").pack(anchor="w", pady=(12, 4))
        note = ctk.CTkTextbox(form, height=75)
        note.pack(fill="x")
        if row["note"]:
            note.insert("1.0", row["note"])

        def save():
            data = {key: var.get() for key, var in variables.items()}
            data["note"] = note.get("1.0", "end-1c")
            try:
                service.save_grade(self.user, row["enrollment_id"], data)
            except (ValueError, PermissionError, Error) as exc:
                self.handle_error(exc, dialog)
                return
            dialog.destroy()
            self.load_data()
            messagebox.showinfo("Thành công", "Đã lưu điểm thi.", parent=self)

        ctk.CTkButton(dialog, text="Lưu điểm", height=38, fg_color="#16A34A", hover_color="#15803D",
                      command=save).pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkButton(dialog, text="Hủy", fg_color="#64748B", command=dialog.destroy).pack(fill="x", padx=20, pady=(0, 15))

    def delete_grade(self):
        if not self.is_admin:
            return
        row = self.selected()
        if not row or row["grade_id"] is None:
            return
        if not messagebox.askyesno("Xác nhận xóa", f'Xóa toàn bộ điểm của {row["student_code"]} - {row["full_name"]}? Đăng ký học phần vẫn được giữ lại.', parent=self):
            return
        try:
            count = service.delete_grade(self.user, row["enrollment_id"])
        except (ValueError, PermissionError, Error) as exc:
            self.handle_error(exc)
            return
        self.load_data()
        if count:
            messagebox.showinfo("Thành công", "Đã xóa điểm; không xóa đăng ký học phần.", parent=self)
        else:
            messagebox.showwarning("Thông báo", "Bản ghi điểm không còn tồn tại.", parent=self)
