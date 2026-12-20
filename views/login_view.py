import customtkinter as ctk
from tkinter import messagebox
from mysql.connector import Error
from services.auth_service import login


class LoginView(ctk.CTkFrame):

    def __init__(self, master, on_login_success):
        super().__init__(master, fg_color="#FFFFFF")

        self.on_login_success = on_login_success

        self.pack(fill="both", expand=True)

        self.build_ui()

    def build_ui(self):

        # KHUNG BEN TRAI
        left_frame = ctk.CTkFrame(
            self,
            width=340,
            corner_radius=0,
            fg_color="#17365D"
        )

        left_frame.pack(
            side="left",
            fill="both"
        )

        left_frame.pack_propagate(False)

        ctk.CTkLabel(
            left_frame,
            text="STUDENT\nGRADE MANAGER",
            font=("Arial", 28, "bold"),
            text_color="white"
        ).place(relx=0.5, rely=0.4, anchor="center")

        ctk.CTkLabel(
            left_frame,
            text="Quản lý điểm thi sinh viên",
            font=("Arial", 15),
            text_color="#BFDBFE"
        ).place(relx=0.5, rely=0.55, anchor="center")

        ctk.CTkLabel(
            left_frame,
            text="Version 1.0.0",
            text_color="white"
        ).place(relx=0.5, rely=0.93, anchor="center")

        # KHUNG BEN PHAI
        right_frame = ctk.CTkFrame(
            self,
            fg_color="#FFFFFF",
            corner_radius=0
        )

        right_frame.pack(
            side="right",
            fill="both",
            expand=True
        )

        form = ctk.CTkFrame(
            right_frame,
            fg_color="transparent"
        )

        form.place(
            relx=0.5,
            rely=0.5,
            anchor="center"
        )

        ctk.CTkLabel(
            form,
            text="ĐĂNG NHẬP",
            font=("Arial", 30, "bold"),
            text_color="#17365D"
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            form,
            text="Chào mừng bạn đến với hệ thống",
            text_color="#64748B"
        ).pack(pady=(0, 30))

        # TEN DANG NHAP
        ctk.CTkLabel(
            form,
            text="Tên đăng nhập",
            text_color="#334155"
        ).pack(anchor="w")

        self.username_entry = ctk.CTkEntry(
            form,
            width=330,
            height=42,
            placeholder_text="Nhập tên đăng nhập"
        )

        self.username_entry.pack(pady=(5, 15))

        # MAT KHAU
        ctk.CTkLabel(
            form,
            text="Mật khẩu",
            text_color="#334155"
        ).pack(anchor="w")

        self.password_entry = ctk.CTkEntry(
            form,
            width=330,
            height=42,
            placeholder_text="Nhập mật khẩu",
            show="*"
        )

        self.password_entry.pack(pady=(5, 12))

        # HIEN THI MAT KHAU
        self.show_password = ctk.CTkCheckBox(
            form,
            text="Hiển thị mật khẩu",
            text_color="#334155",
            command=self.toggle_password
        )

        self.show_password.pack(
            anchor="w",
            pady=(0, 20)
        )

        # NUT DANG NHAP
        ctk.CTkButton(
            form,
            text="ĐĂNG NHẬP",
            width=330,
            height=44,
            font=("Arial", 15, "bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self.handle_login
        ).pack()

        self.username_entry.bind(
            "<Return>",
            lambda event: self.handle_login()
        )

        self.password_entry.bind(
            "<Return>",
            lambda event: self.handle_login()
        )

        self.username_entry.focus_set()

    def toggle_password(self):

        if self.show_password.get():
            self.password_entry.configure(show="")
        else:
            self.password_entry.configure(show="*")

    def handle_login(self):

        username = self.username_entry.get()
        password = self.password_entry.get()

        try:
            success, message, user = login(
                username,
                password
            )

            if success:
                self.on_login_success(user)

            else:
                messagebox.showwarning(
                    "Đăng nhập thất bại",
                    message
                )

        except Error:
            messagebox.showerror(
                "Lỗi kết nối",
                "Không thể truy cập cơ sở dữ liệu."
            )