"""Giao dien quan ly tai khoan Admin/Giang vien."""
import customtkinter as ctk
from tkinter import ttk, messagebox
from mysql.connector import Error
from services import account_service as service


class UserView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color="#F1F5F9")
        self.user = user
        self.rows = {}
        self.pack(fill="both", expand=True)
        if user.get("role_name") != "ADMIN":
            ctk.CTkLabel(self, text="Bạn không có quyền truy cập.", text_color="#DC2626").pack(pady=35)
            return
        self.build_ui()
        self.load_data()

    def build_ui(self):
        ctk.CTkLabel(self, text="Quản lý tài khoản", font=("Arial", 28, "bold"),
                     text_color="#17365D").pack(anchor="w", padx=20, pady=(20, 5))
        ctk.CTkLabel(self, text="Quản lý tài khoản Admin và Giảng viên", text_color="#64748B").pack(anchor="w", padx=20)
        search = ctk.CTkFrame(self, fg_color="transparent")
        search.pack(fill="x", padx=20, pady=15)
        self.search = ctk.CTkEntry(search, height=38, placeholder_text="Tìm tên đăng nhập, họ tên hoặc email...")
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search.bind("<Return>", lambda event: self.load_data())
        ctk.CTkButton(search, text="Tìm kiếm", width=90, command=self.load_data).pack(side="left", padx=4)
        ctk.CTkButton(search, text="Làm mới", width=90, fg_color="#64748B", command=self.refresh).pack(side="left", padx=4)

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 12))
        ctk.CTkButton(actions, text="+ Thêm tài khoản", fg_color="#16A34A", hover_color="#15803D",
                      command=self.open_form).pack(side="left", padx=(0, 8))
        self.edit_button = ctk.CTkButton(actions, text="Sửa", width=80, command=self.edit, state="disabled")
        self.edit_button.pack(side="left", padx=4)
        self.toggle_button = ctk.CTkButton(actions, text="Khóa / mở khóa", width=130, command=self.toggle,
                                            fg_color="#D97706", hover_color="#B45309", state="disabled")
        self.toggle_button.pack(side="left", padx=4)
        self.delete_button = ctk.CTkButton(actions, text="Xóa", width=80, fg_color="#DC2626",
                                            hover_color="#B91C1C", command=self.delete, state="disabled")
        self.delete_button.pack(side="left", padx=4)

        table = ctk.CTkFrame(self, fg_color="white")
        table.pack(fill="both", expand=True, padx=20)
        table.grid_rowconfigure(0, weight=1)
        table.grid_columnconfigure(0, weight=1)
        columns = [("username", "Tên đăng nhập", 130), ("name", "Họ và tên", 180),
                   ("email", "Email", 200), ("role", "Vai trò", 115),
                   ("active", "Trạng thái", 120)]
        self.tree = ttk.Treeview(table, columns=[x[0] for x in columns],
                                 show="headings", selectmode="browse")
        for key, label, width in columns:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=75, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        vbar.grid(row=0, column=1, sticky="ns")
        hbar = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        hbar.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        self.tree.tag_configure("locked", foreground="#B91C1C")
        self.tree.bind("<<TreeviewSelect>>", lambda event: self.update_actions())
        self.total = ctk.CTkLabel(self, text="Số kết quả: 0")
        self.total.pack(anchor="w", padx=20, pady=10)

    def handle_error(self, exc, parent=None):
        if isinstance(exc, Error):
            if exc.errno == 1062:
                msg = "Tên đăng nhập hoặc email đã tồn tại."
            elif exc.errno == 1451:
                msg = "Tài khoản đang được sử dụng trong học phần hoặc điểm thi. Hãy khóa tài khoản thay vì xóa."
            else:
                msg = "Không thể thực hiện thao tác với cơ sở dữ liệu. Vui lòng thử lại."
            messagebox.showerror("Lỗi", msg, parent=parent or self)
        else:
            messagebox.showwarning("Thông báo", str(exc), parent=parent or self)

    def load_data(self):
        try:
            rows = service.list_accounts(self.user, self.search.get())
        except (Error, PermissionError) as exc:
            self.handle_error(exc)
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.rows.clear()
        for row in rows:
            key = str(row["user_id"])
            self.rows[key] = row
            self.tree.insert("", "end", iid=key,
                values=(row["username"], row["full_name"], row["email"] or "",
                        "Quản trị viên" if row["role_name"] == "ADMIN" else "Giảng viên",
                        "Hoạt động" if row["is_active"] else "Đã khóa"),
                tags=() if row["is_active"] else ("locked",))
        self.total.configure(text=f"Số kết quả: {len(rows)}")
        self.update_actions()

    def refresh(self):
        self.search.delete(0, "end")
        self.load_data()

    def selected(self):
        selection = self.tree.selection()
        return self.rows.get(selection[0]) if selection else None

    def update_actions(self):
        row = self.selected()
        allowed = self.can_manage(row)
        state = "normal" if allowed else "disabled"
        for button in (self.edit_button, self.toggle_button, self.delete_button):
            button.configure(state=state)
        self.toggle_button.configure(text=("Khóa tài khoản" if row["is_active"] else "Mở khóa") if allowed else "Khóa / mở khóa")

    def can_manage(self, row):
        return bool(row and row["role_name"] in service.ROLES
                    and row["user_id"] != self.user["user_id"]
                    and row["username"].lower() != "admin")

    def edit(self):
        row = self.selected()
        if self.can_manage(row):
            self.open_form(row)

    def open_form(self, row=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Sửa thông tin tài khoản" if row else "Thêm tài khoản")
        dialog.geometry("510x650" if not row else "510x430")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        form = ctk.CTkScrollableFrame(dialog)
        form.pack(fill="both", expand=True, padx=15, pady=12)
        fields = [("username", "Tên đăng nhập (*)"), ("full_name", "Họ và tên (*)"), ("email", "Email"), ("role_name", "Vai trò (*)")]
        if row is None:
            fields.extend([("password", "Mật khẩu (tối thiểu 6 ký tự) (*)"), ("confirm", "Nhập lại mật khẩu (*)")])
        entries = {}
        for key, label in fields:
            ctk.CTkLabel(form, text=label).pack(anchor="w", pady=(8, 3))
            if key == "role_name":
                role_labels = {"LECTURER": "Giảng viên", "ADMIN": "Quản trị viên (Admin)"}
                entry = ctk.CTkComboBox(form, values=list(role_labels.values()), state="readonly", height=35)
                entry.pack(fill="x")
                entry.set(role_labels[row["role_name"]] if row else role_labels["LECTURER"])
                if row:
                    entry.configure(state="disabled")
                entries[key] = entry
                continue
            entry = ctk.CTkEntry(form, height=35, show="*" if key in ("password", "confirm") else "")
            entry.pack(fill="x")
            if row and row.get(key) is not None:
                entry.insert(0, str(row[key]))
            if row and key == "username":
                entry.configure(state="disabled")
            entries[key] = entry

        def save():
            data = {key: entry.get() for key, entry in entries.items()}
            try:
                if row is None:
                    data["role_name"] = {"Giảng viên": "LECTURER", "Quản trị viên (Admin)": "ADMIN"}.get(data["role_name"])
                    if data["role_name"] == "ADMIN":
                        if not messagebox.askyesno("Xác nhận", "Tài khoản này sẽ có đầy đủ quyền quản trị. Bạn có muốn tiếp tục?", parent=dialog):
                            return
                    service.create_account(self.user, data)
                else:
                    service.update_account(self.user, row["user_id"], data)
            except (ValueError, PermissionError, Error) as exc:
                self.handle_error(exc, dialog)
                return
            dialog.destroy()
            self.refresh()
            messagebox.showinfo("Thành công", "Đã lưu tài khoản.", parent=self)

        ctk.CTkButton(dialog, text="Lưu thông tin", fg_color="#16A34A", command=save).pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkButton(dialog, text="Hủy", fg_color="#64748B", command=dialog.destroy).pack(fill="x", padx=20, pady=(0, 15))

    def toggle(self):
        row = self.selected()
        if not self.can_manage(row):
            return
        active = not bool(row["is_active"])
        action = "mở khóa" if active else "khóa"
        if not messagebox.askyesno("Xác nhận", f"Bạn có muốn {action} tài khoản {row['username']}?", parent=self):
            return
        try:
            service.set_active(self.user, row["user_id"], active)
        except (ValueError, PermissionError, Error) as exc:
            self.handle_error(exc)
            return
        self.refresh()
        messagebox.showinfo("Thành công", f"Đã {action} tài khoản.", parent=self)

    def delete(self):
        row = self.selected()
        if not self.can_manage(row):
            return
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa tài khoản {row['username']}? Thao tác này không thể hoàn tác.", parent=self):
            return
        try:
            count = service.delete_account(self.user, row["user_id"])
        except (PermissionError, Error) as exc:
            self.handle_error(exc)
            return
        self.refresh()
        if count:
            messagebox.showinfo("Thành công", "Đã xóa tài khoản.", parent=self)
        else:
            messagebox.showwarning("Thông báo", "Tài khoản không còn tồn tại.", parent=self)
