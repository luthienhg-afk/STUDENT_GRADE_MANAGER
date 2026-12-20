"""Giao dien CRUD dung chung cho lop hoc phan va dang ky."""
import customtkinter as ctk
from tkinter import ttk, messagebox
from mysql.connector import Error


class AcademicCrudView(ctk.CTkFrame):
    title_text = ""
    singular = ""
    primary_key = ""
    columns = ()
    search_hint = ""
    duplicate_message = "Dữ liệu đã tồn tại."

    def __init__(self, master, user):
        super().__init__(master, fg_color="#F1F5F9")
        self.user = user
        self.is_admin = user.get("role_name") == "ADMIN"
        self.rows = {}
        self.pack(fill="both", expand=True)
        self.build_ui()
        self.load_data()

    def build_ui(self):
        ctk.CTkLabel(self, text=self.title_text, font=("Arial", 28, "bold"),
                     text_color="#17365D").pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(self, text="Toàn bộ dữ liệu" if self.is_admin else "Chỉ xem các lớp học phần được phân công",
                     text_color="#64748B").pack(anchor="w", padx=20)
        search = ctk.CTkFrame(self, fg_color="transparent")
        search.pack(fill="x", padx=20, pady=15)
        self.search = ctk.CTkEntry(search, height=38, placeholder_text=self.search_hint)
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search.bind("<Return>", lambda event: self.load_data())
        ctk.CTkButton(search, text="Tìm kiếm", width=90, command=self.load_data).pack(side="left", padx=4)
        ctk.CTkButton(search, text="Làm mới", width=90, fg_color="#64748B", command=self.refresh).pack(side="left", padx=4)
        if self.is_admin:
            actions = ctk.CTkFrame(self, fg_color="transparent")
            actions.pack(fill="x", padx=20, pady=(0, 12))
            ctk.CTkButton(actions, text=f"+ Thêm {self.singular}", fg_color="#16A34A",
                          hover_color="#15803D", command=self.open_form).pack(side="left", padx=(0, 8))
            ctk.CTkButton(actions, text="Sửa", width=90, command=self.edit).pack(side="left", padx=4)
            ctk.CTkButton(actions, text="Xóa", width=90, fg_color="#DC2626",
                          hover_color="#B91C1C", command=self.delete).pack(side="left", padx=4)

        table = ctk.CTkFrame(self, fg_color="white")
        table.pack(fill="both", expand=True, padx=20)
        table.grid_rowconfigure(0, weight=1)
        table.grid_columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(table, columns=[col[0] for col in self.columns],
                                 show="headings", selectmode="browse")
        for key, label, width in self.columns:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=70, anchor="center", stretch=False)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        vbar.grid(row=0, column=1, sticky="ns")
        hbar = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        hbar.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        if self.is_admin:
            self.tree.bind("<Double-1>", lambda event: self.edit() if self.tree.identify_row(event.y) else None)
        self.total = ctk.CTkLabel(self, text="Số kết quả: 0")
        self.total.pack(anchor="w", padx=20, pady=10)

    def handle_error(self, exc, parent=None):
        if isinstance(exc, Error):
            if exc.errno == 1062:
                msg = self.duplicate_message
            elif exc.errno == 1451:
                msg = "Không thể xóa vì dữ liệu đang được sử dụng ở bảng khác."
            elif exc.errno == 1452:
                msg = "Dữ liệu liên quan không còn tồn tại. Vui lòng làm mới và chọn lại."
            else:
                msg = "Không thể thao tác với MySQL. Vui lòng thử lại."
            messagebox.showerror("Lỗi", msg, parent=parent or self)
        else:
            messagebox.showwarning("Thông báo", str(exc), parent=parent or self)

    def load_data(self):
        try:
            rows = self.read_rows(self.search.get())
        except (Error, PermissionError, ValueError) as exc:
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.rows.clear()
            self.total.configure(text="Không tải được dữ liệu")
            self.handle_error(exc)
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.rows.clear()
        for row in rows:
            key = str(row[self.primary_key])
            self.rows[key] = row
            self.tree.insert("", "end", iid=key, values=self.display_values(row))
        self.total.configure(text=f"Số kết quả: {len(rows)}")

    def refresh(self):
        self.search.delete(0, "end")
        self.load_data()

    def selected(self):
        keys = self.tree.selection()
        if not keys:
            messagebox.showwarning("Thông báo", f"Vui lòng chọn {self.singular}.", parent=self)
            return None
        return self.rows.get(keys[0])

    def edit(self):
        if not self.is_admin:
            return
        row = self.selected()
        if row is not None:
            self.open_form(row)

    def open_form(self, row=None):
        if not self.is_admin:
            return
        try:
            self.check_edit(row)
            fields = self.form_fields(row)
        except (Error, PermissionError, ValueError) as exc:
            self.handle_error(exc)
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"{'Sửa' if row is not None else 'Thêm'} {self.singular}")
        dialog.geometry("580x590")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        form = ctk.CTkScrollableFrame(dialog)
        form.pack(fill="both", expand=True, padx=15, pady=12)
        getters = {}
        for key, label, options in fields:
            ctk.CTkLabel(form, text=label).pack(anchor="w", pady=(10, 4))
            if options is None:
                entry = ctk.CTkEntry(form, height=36)
                entry.pack(fill="x")
                if row and row.get(key) is not None:
                    entry.insert(0, str(row[key]))
                getters[key] = entry.get
            else:
                # options is a display label -> database id map (None for not selected).
                box = ctk.CTkComboBox(form, values=list(options), state="readonly", height=36)
                box.pack(fill="x")
                selected_value = row.get(key) if row else None
                chosen = next((name for name, value in options.items() if value == selected_value), next(iter(options)))
                box.set(chosen)
                getters[key] = lambda widget=box, choices=options: choices.get(widget.get())

        def save():
            data = {key: getter() for key, getter in getters.items()}
            try:
                if row is None:
                    self.add_record(data)
                else:
                    self.update_record(row[self.primary_key], data)
            except (Error, PermissionError, ValueError) as exc:
                self.handle_error(exc, dialog)
                return
            dialog.destroy()
            self.refresh()
            messagebox.showinfo("Thành công", "Đã lưu thông tin.", parent=self)

        ctk.CTkButton(dialog, text="Lưu thông tin", height=38, fg_color="#16A34A", command=save).pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkButton(dialog, text="Hủy", fg_color="#64748B", command=dialog.destroy).pack(fill="x", padx=20, pady=(0, 15))

    def check_edit(self, row):
        pass

    def delete(self):
        if not self.is_admin:
            return
        row = self.selected()
        if row is None:
            return
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa {self.record_label(row)}?", parent=self):
            return
        try:
            count = self.delete_record(row[self.primary_key])
        except (Error, PermissionError, ValueError) as exc:
            self.handle_error(exc)
            return
        self.refresh()
        if count:
            messagebox.showinfo("Thành công", "Đã xóa dữ liệu.", parent=self)
        else:
            messagebox.showwarning("Thông báo", "Dữ liệu không còn tồn tại.", parent=self)
