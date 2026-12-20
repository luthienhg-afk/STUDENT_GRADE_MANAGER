import customtkinter as ctk

from views.login_view import LoginView
from views.dashboard_view import DashboardView


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class StudentGradeManager(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Student Grade Manager")
        self.geometry("1200x750")
        self.minsize(1000, 700)

        self.current_view = None
        self.current_user = None

        self.show_login()

    def clear_view(self):

        if self.current_view is not None:
            self.current_view.destroy()
            self.current_view = None

    def show_login(self):

        self.clear_view()
        self.current_user = None

        self.title("Student Grade Manager - Đăng nhập")

        self.current_view = LoginView(
            self,
            self.show_dashboard
        )

    def show_dashboard(self, user):

        self.clear_view()
        self.current_user = user

        self.title("Student Grade Manager - Trang chủ")

        self.current_view = DashboardView(
            self,
            user,
            self.show_login
        )


if __name__ == "__main__":

    app = StudentGradeManager()
    app.mainloop()
    