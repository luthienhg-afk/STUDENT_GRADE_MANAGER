"""Giao diện CRUD dùng chung cho lớp và môn học."""
import customtkinter as ctk
from tkinter import ttk, messagebox
from mysql.connector import Error
from services import catalog_service as service


class CatalogView(ctk.CTkFrame):
    def __init__(self, master, user, kind, title, singular, pk, fields):
        super().__init__(master, fg_color="#F1F5F9")
        self.user, self.kind = user, kind
        self.title_text, self.singular, self.pk = title, singular, pk
        self.fields = fields
        self.is_admin = user.get("role_name") == "ADMIN"
        self.rows = {}
        self.pack(fill="both", expand=True)
        self.build_ui()
        self.load_data()

    def build_ui(self):
        ctk.CTkLabel(self, text=self.title_text, font=("Arial", 28, "bold"),
                     text_color="#17365D").pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(self, text="Quản lý danh mục trong hệ thống" if self.is_admin else "Chế độ chỉ xem",
                     text_color="#64748B").pack(anchor="w", padx=20)
        search = ctk.CTkFrame(self, fg_color="transparent")
        search.pack(fill="x", padx=20, pady=15)
        self.search = ctk.CTkEntry(search, height=38, placeholder_text=("Tìm theo tên học kỳ hoặc năm học..." if self.kind == "semesters" else "Tìm theo mã hoặc tên..."))
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search.bind("<Return>", lambda event: self.load_data())
        ctk.CTkButton(search, text="Tìm kiếm", width=90, command=self.load_data).pack(side="left", padx=4)
        ctk.CTkButton(search, text="Làm mới", width=90, fg_color="#64748B", command=self.refresh).pack(side="left", padx=4)
        if self.is_admin:
            actions = ctk.CTkFrame(self, fg_color="transparent")
            actions.pack(fill="x", padx=20, pady=(0, 12))
            ctk.CTkButton(actions, text=f"+ Thêm {self.singular}", fg_color="#16A34A", hover_color="#15803D", command=self.open_form).pack(side="left", padx=(0, 8))
            ctk.CTkButton(actions, text="Sửa", width=90, command=self.edit).pack(side="left", padx=4)
            ctk.CTkButton(actions, text="Xóa", width=90, fg_color="#DC2626", hover_color="#B91C1C", command=self.delete).pack(side="left", padx=4)
        table = ctk.CTkFrame(self, fg_color="white")
        table.pack(fill="both", expand=True, padx=20)
        table.grid_rowconfigure(0, weight=1)
        table.grid_columnconfigure(0, weight=1)
        keys = [key for key, _, _ in self.fields]
        self.tree = ttk.Treeview(table, columns=keys, show="headings", selectmode="browse")
        for key, label, width in self.fields:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=70, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        hbar = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        vbar.grid(row=0, column=1, sticky="ns")
        hbar.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        if self.is_admin:
            self.tree.bind("<Double-1>", lambda event: self.edit())
        self.total = ctk.CTkLabel(self, text="Số kết quả: 0")
        self.total.pack(anchor="w", padx=20, pady=10)

    def load_data(self):
        try:
            rows = service.list_items(self.user, self.kind, self.search.get())
        except (Error, PermissionError) as exc:
            messagebox.showerror("Lỗi", str(exc), parent=self)
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.rows.clear()
        for row in rows:
            item_id = str(row[self.pk])
            self.rows[item_id] = row
            self.tree.insert("", "end", iid=item_id, values=[row[key] if row[key] is not None else "" for key, _, _ in self.fields])
        self.total.configure(text=f"Số kết quả: {len(rows)}")

    def refresh(self):
        self.search.delete(0, "end")
        self.load_data()

    def selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Thông báo", f"Vui lòng chọn {self.singular}.", parent=self)
            return None
        return self.rows[selection[0]]

    def edit(self):
        if not self.is_admin:
            return
        row = self.selected()
        if row is not None:
            self.open_form(row)

    def open_form(self, row=None):
        if not self.is_admin:
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"{'Sửa' if row else 'Thêm'} {self.singular}")
        dialog.geometry("500x500")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        form = ctk.CTkScrollableFrame(dialog)
        form.pack(fill="both", expand=True, padx=15, pady=12)
        entries = {}
        for i, (key, label, _) in enumerate(self.fields):
            required = i < 2 or key == "credits"
            ctk.CTkLabel(form, text=label + (" (*)" if required else "")).pack(anchor="w", pady=(8, 3))
            entry = ctk.CTkEntry(form, height=35)
            entry.pack(fill="x")
            if row and row[key] is not None:
                entry.insert(0, str(row[key]))
            entries[key] = entry

        def save():
            data = {key: entry.get() for key, entry in entries.items()}
            try:
                if row is None:
                    service.add_item(self.user, self.kind, data)
                else:
                    service.update_item(self.user, self.kind, row[self.pk], data)
            except (ValueError, PermissionError) as exc:
                messagebox.showwarning("Thông báo", str(exc), parent=dialog)
                return
            except Error as exc:
                msg = ("Học kỳ này đã tồn tại trong năm học." if self.kind == "semesters" else "Mã đã tồn tại.") if exc.errno == 1062 else str(exc)
                messagebox.showerror("Lỗi", msg, parent=dialog)
                return
            dialog.destroy()
            self.refresh()
            messagebox.showinfo("Thành công", "Đã lưu thông tin.", parent=self)

        ctk.CTkButton(dialog, text="Lưu thông tin", fg_color="#16A34A", command=save).pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkButton(dialog, text="Hủy", fg_color="#64748B", command=dialog.destroy).pack(fill="x", padx=20, pady=(0, 15))

    def delete(self):
        if not self.is_admin:
            return
        row = self.selected()
        if row is None:
            return
        name = f"{row['semester_name']} - {row['academic_year']}" if self.kind == "semesters" else row[self.fields[1][0]]
        if not messagebox.askyesno("Xác nhận xóa", f"Bạn có muốn xóa {name} không?", parent=self):
            return
        try:
            count = service.delete_item(self.user, self.kind, row[self.pk])
        except (Error, PermissionError) as exc:
            msg = "Không thể xóa vì dữ liệu đang được sử dụng ở bảng khác." if isinstance(exc, Error) and exc.errno == 1451 else str(exc)
            messagebox.showerror("Lỗi", msg, parent=self)
            return
        self.refresh()
        if count:
            messagebox.showinfo("Thành công", "Đã xóa dữ liệu.", parent=self)
        else:
            messagebox.showwarning("Thông báo", "Dữ liệu không còn tồn tại.", parent=self)
