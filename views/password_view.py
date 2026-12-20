"""Giao dien bao mat tai khoan - CustomTkinter."""
import customtkinter as ctk
from tkinter import messagebox
from mysql.connector import Error
from services import password_service as service


class PasswordView(ctk.CTkFrame):
    def __init__(self, master, user, on_logout):
        super().__init__(master, fg_color="#F1F5F9")
        self.user = user
        self.on_logout = on_logout
        self.pack(fill="both", expand=True)

        ctk.CTkLabel(self, text="Bảo mật tài khoản",
                     font=("Arial", 28, "bold"), text_color="#17365D").pack(
                         anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(self, text=f"Tài khoản: {user['username']}",
                     text_color="#64748B").pack(anchor="w", padx=24, pady=(0, 12))

        tabs = ctk.CTkTabview(self, fg_color="#FFFFFF")
        tabs.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        change_tab = tabs.add("Đổi mật khẩu")
        self._build_change_form(change_tab)
        if user["role_name"] == "ADMIN":
            reset_tab = tabs.add("Đặt lại mật khẩu giảng viên")
            self._build_reset_form(reset_tab)

    @staticmethod
    def _form(parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="#FFFFFF")
        scroll.pack(fill="both", expand=True)
        form = ctk.CTkFrame(scroll, fg_color="transparent")
        form.pack(fill="x", padx=18, pady=12)
        return form

    @staticmethod
    def _field(parent, label):
        ctk.CTkLabel(parent, text=label, text_color="#334155",
                     font=("Arial", 14)).pack(anchor="w", pady=(14, 4))
        entry = ctk.CTkEntry(parent, height=40, show="*")
        entry.pack(fill="x")
        return entry

    @staticmethod
    def _show_passwords(parent, entries):
        def toggle():
            for entry in entries:
                entry.configure(show="" if check.get() else "*")
        check = ctk.CTkCheckBox(parent, text="Hiển thị mật khẩu", command=toggle)
        check.pack(anchor="w", pady=16)

    @staticmethod
    def _clear(entries):
        for entry in entries:
            entry.delete(0, "end")

    def _handle_error(self, exc):
        if isinstance(exc, Error):
            messagebox.showerror("Lỗi", "Không thể cập nhật dữ liệu. Vui lòng kiểm tra kết nối MySQL.", parent=self)
        else:
            messagebox.showwarning("Thông báo", str(exc), parent=self)

    def _build_change_form(self, parent):
        form = self._form(parent)
        ctk.CTkLabel(form, text="Đổi mật khẩu cá nhân", font=("Arial", 20, "bold"),
                     text_color="#17365D").pack(anchor="w")
        ctk.CTkLabel(form, text="Mật khẩu mới cần ít nhất 12 ký tự (tối đa 72 byte).",
                     text_color="#64748B", wraplength=480, justify="left").pack(anchor="w", pady=(4, 0))
        current = self._field(form, "Mật khẩu hiện tại")
        new = self._field(form, "Mật khẩu mới")
        confirm = self._field(form, "Nhập lại mật khẩu mới")
        entries = (current, new, confirm)
        self._show_passwords(form, entries)

        def save():
            try:
                service.change_password(self.user, current.get(), new.get(), confirm.get())
            except (Error, ValueError, PermissionError) as exc:
                self._handle_error(exc)
                current.delete(0, "end")
                return
            self._clear(entries)
            messagebox.showinfo("Thành công",
                                "Đã đổi mật khẩu. Vui lòng đăng nhập lại bằng mật khẩu mới.",
                                parent=self)
            self.on_logout()

        ctk.CTkButton(form, text="Đổi mật khẩu", height=42,
                      fg_color="#2563EB", hover_color="#1D4ED8", command=save).pack(fill="x")

    def _build_reset_form(self, parent):
        form = self._form(parent)
        ctk.CTkLabel(form, text="Đặt lại mật khẩu giảng viên", font=("Arial", 20, "bold"),
                     text_color="#17365D").pack(anchor="w")
        ctk.CTkLabel(form, text="Chọn tài khoản và xác nhận mật khẩu Admin trước khi đặt lại.",
                     text_color="#64748B", wraplength=480, justify="left").pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(form, text="Tài khoản giảng viên", text_color="#334155").pack(
            anchor="w", pady=(14, 4))
        map_users = {}
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x")
        chooser = ctk.CTkComboBox(row, state="readonly", values=["Chưa có dữ liệu"], height=40)
        chooser.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def refresh():
            try:
                lecturers = service.list_lecturers(self.user)
            except (Error, PermissionError) as exc:
                map_users.clear()
                chooser.configure(values=["Không tải được dữ liệu"])
                chooser.set("Không tải được dữ liệu")
                self._handle_error(exc)
                return
            map_users.clear()
            for item in lecturers:
                label = f"{item['username']} — {item['full_name']}"
                map_users[label] = item["user_id"]
            values = list(map_users) or ["Không có giảng viên đang hoạt động"]
            chooser.configure(values=values)
            chooser.set(values[0])

        ctk.CTkButton(row, text="Làm mới", width=90, height=40,
                      fg_color="#64748B", command=refresh).pack(side="left")
        admin_password = self._field(form, "Mật khẩu hiện tại của Admin")
        new = self._field(form, "Mật khẩu mới cho giảng viên (tối thiểu 12 ký tự)")
        confirm = self._field(form, "Nhập lại mật khẩu mới")
        entries = (admin_password, new, confirm)
        self._show_passwords(form, entries)

        def save():
            lecturer_id = map_users.get(chooser.get())
            if lecturer_id is None:
                messagebox.showwarning("Thông báo", "Vui lòng chọn giảng viên hợp lệ.", parent=self)
                return
            if not messagebox.askyesno("Xác nhận", f"Đặt lại mật khẩu cho {chooser.get()}?", parent=self):
                return
            try:
                service.reset_lecturer_password(
                    self.user, lecturer_id, admin_password.get(), new.get(), confirm.get()
                )
            except (Error, ValueError, PermissionError) as exc:
                self._handle_error(exc)
                admin_password.delete(0, "end")
                return
            self._clear(entries)
            messagebox.showinfo("Thành công", "Đã đặt lại mật khẩu giảng viên. Hãy thông báo mật khẩu mới riêng cho giảng viên.", parent=self)

        ctk.CTkButton(form, text="Đặt lại mật khẩu", height=42,
                      fg_color="#2563EB", hover_color="#1D4ED8", command=save).pack(fill="x")
        refresh()
