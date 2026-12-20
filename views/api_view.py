"""Trang kiểm tra API trực tiếp trong ứng dụng desktop."""
from tkinter import ttk, messagebox
import customtkinter as ctk
from api.api_client import ApiClient, ApiError, BASE_URL

NAVY = "#17365D"
BLUE = "#2563EB"
SLATE = "#64748B"
ALL = "Tất cả"

# Cột hiển thị có chủ đích; không render token hay dữ liệu xác thực.
COLUMNS = {
    "Sinh viên": (("student_code","Mã SV",110),("full_name","Họ và tên",210),("class_code","Lớp",120),("is_active","Hoạt động",100)),
    "Lớp học phần": (("section_code","Mã học phần",125),("section_name","Tên lớp học phần",220),("subject_name","Môn học",200),("semester_name","Học kỳ",130),("lecturer_name","Giảng viên",180),("enrollment_count","Đăng ký",90)),
    "Đăng ký học phần": (("student_code","Mã SV",110),("full_name","Họ và tên",210),("section_code","Mã học phần",125),("subject_name","Môn học",200),("semester_name","Học kỳ",130),("enrollment_date","Ngày đăng ký",140)),
    "Bảng điểm": (("student_code","Mã SV",100),("full_name","Họ và tên",190),("attendance_score","CC",80),("midterm_score","GK",80),("final_score","CK",80),("total_score","Tổng",80),("grade_letter","Chữ",70),("result","Kết quả",140)),
    "Thống kê điểm": (("student_code","Mã SV",100),("full_name","Họ và tên",190),("section_code","Mã học phần",130),("subject_name","Môn học",190),("total_score","Tổng điểm",90),("grade_letter","Chữ",70),("result","Kết quả",140)),
}


class ApiView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color="#F1F5F9", corner_radius=0)
        self.user = user
        self.client = ApiClient()
        self.section_ids = {ALL: None}
        self.pack(fill="both", expand=True)
        self.build()

    def build(self):
        ctk.CTkLabel(self,text="Kết nối REST API",font=("Arial",28,"bold"),text_color=NAVY).pack(anchor="w",padx=24,pady=(20,2))
        ctk.CTkLabel(self,text="Kiểm tra và truy xuất dữ liệu MySQL thông qua máy chủ Flask",text_color=SLATE).pack(anchor="w",padx=24,pady=(0,14))
        connection = ctk.CTkFrame(self,fg_color="white",corner_radius=12)
        connection.pack(fill="x",padx=20,pady=(0,12))
        top = ctk.CTkFrame(connection,fg_color="transparent")
        top.pack(fill="x",padx=16,pady=(12,4))
        ctk.CTkLabel(top,text=BASE_URL,font=("Consolas",13),text_color=NAVY).pack(side="left")
        ctk.CTkButton(top,text="Kiểm tra kết nối",width=140,command=self.check,fg_color="#475569",height=34).pack(side="right")
        self.state_label = ctk.CTkLabel(connection,text="Chưa xác thực API",text_color=SLATE,font=("Arial",14))
        self.state_label.pack(anchor="w",padx=16,pady=(0,4))
        auth = ctk.CTkFrame(connection,fg_color="transparent")
        auth.pack(fill="x",padx=16,pady=(0,12))
        ctk.CTkLabel(auth,text=f"Tài khoản: {self.user.get('username','')}",text_color=NAVY).pack(side="left",padx=(0,12))
        self.password = ctk.CTkEntry(auth,show="*",placeholder_text="Nhập mật khẩu hiện tại",height=34)
        self.password.pack(side="left",fill="x",expand=True,padx=(0,8))
        self.password.bind("<Return>",lambda event:self.connect())
        self.login_button=ctk.CTkButton(auth,text="Đăng nhập API",fg_color=BLUE,command=self.connect,height=34)
        self.login_button.pack(side="left",padx=(0,8))
        self.logout_button=ctk.CTkButton(auth,text="Ngắt kết nối",fg_color="#64748B",command=self.disconnect,height=34,state="disabled")
        self.logout_button.pack(side="left")

        content = ctk.CTkFrame(self,fg_color="white",corner_radius=12)
        content.pack(fill="both",expand=True,padx=20,pady=(0,12))
        controls=ctk.CTkFrame(content,fg_color="transparent")
        controls.pack(fill="x",padx=16,pady=(14,8))
        options=["Lớp học phần","Đăng ký học phần","Bảng điểm","Thống kê điểm"]
        if self.user["role_name"] == "ADMIN":
            options.insert(0,"Sinh viên")
        self.resource=ctk.CTkComboBox(controls,values=options,state="readonly",width=180,height=34,command=self.on_resource)
        self.resource.set(options[0])
        self.resource.pack(side="left",padx=(0,8))
        self.section=ctk.CTkComboBox(controls,values=[ALL],state="disabled",width=180,height=34)
        self.section.set(ALL)
        self.section.pack(side="left",padx=(0,8))
        self.keyword=ctk.CTkEntry(controls,placeholder_text="Tìm kiếm...",height=34)
        self.keyword.pack(side="left",fill="x",expand=True,padx=(0,8))
        self.keyword.bind("<Return>",lambda event:self.load())
        self.load_btn=ctk.CTkButton(controls,text="Tải dữ liệu",width=106,height=34,fg_color=BLUE,state="disabled",command=self.load)
        self.load_btn.pack(side="left")
        self.result=ctk.CTkLabel(content,text="Đăng nhập API để xem dữ liệu.",text_color=SLATE,wraplength=850,justify="left")
        self.result.pack(anchor="w",padx=16,pady=(0,10))
        frame=ttk.Frame(content)
        frame.pack(fill="both",expand=True,padx=16,pady=(0,14))
        self.tree=ttk.Treeview(frame,show="headings")
        sy=ttk.Scrollbar(frame,orient="vertical",command=self.tree.yview)
        sx=ttk.Scrollbar(frame,orient="horizontal",command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        frame.grid_columnconfigure(0,weight=1)
        frame.grid_rowconfigure(0,weight=1)
        self.tree.grid(row=0,column=0,sticky="nsew")
        sy.grid(row=0,column=1,sticky="ns")
        sx.grid(row=1,column=0,sticky="ew")
        self.configure_table(self.resource.get())

    def configure_table(self,resource):
        spec=COLUMNS[resource]
        self.tree.delete(*self.tree.get_children())
        self.tree.configure(columns=[key for key,_,_ in spec])
        for key,label,width in spec:
            self.tree.heading(key,text=label)
            self.tree.column(key,width=width,minwidth=60,anchor="w" if key.endswith("name") else "center",stretch=False)

    def on_resource(self,resource):
        self.configure_table(resource)
        enabled=self.client.token and resource in ("Bảng điểm","Thống kê điểm")
        self.section.configure(state="readonly" if enabled else "disabled")
        self.result.configure(text="Chọn bộ lọc rồi tải dữ liệu." if self.client.token else "Đăng nhập API để xem dữ liệu.")

    def check(self):
        try:
            self.client.health()
            text = "Máy chủ Flask và MySQL đang hoạt động"
            if self.client.token:
                text += " • Đã đăng nhập API"
            self.state_label.configure(text=text,text_color="#15803D")
        except ApiError as exc:
            self.state_label.configure(text=str(exc),text_color="#DC2626")

    def _clear(self):
        self.load_btn.configure(state="disabled")
        self.logout_button.configure(state="disabled")
        self.login_button.configure(state="normal")
        self.password.configure(state="normal")
        self.section.configure(state="disabled",values=[ALL])
        self.section.set(ALL)
        self.section_ids={ALL:None}
        self.result.configure(text="Đăng nhập API để xem dữ liệu.")
        self.tree.delete(*self.tree.get_children())

    def connect(self):
        if self.client.token:
            return
        password=self.password.get()
        if not password:
            messagebox.showinfo("Đăng nhập API","Vui lòng nhập mật khẩu.",parent=self)
            return
        self.password.delete(0,"end")
        try:
            profile=self.client.login(self.user["username"],password)
            if profile["user_id"] != self.user["user_id"] or profile["role_name"] != self.user["role_name"]:
                self.client.logout()
                raise ApiError("Phiên API không trùng khớp với tài khoản desktop.")
            rows=self.client.sections()
            self.section_ids={ALL:None}
            for r in rows:
                self.section_ids[f"{r['section_code']} – {r['section_name']} [#{r['section_id']}]"]=r["section_id"]
            self.section.configure(values=list(self.section_ids))
            self.section.set(ALL)
            self.login_button.configure(state="disabled")
            self.password.configure(state="disabled")
            self.logout_button.configure(state="normal")
            self.load_btn.configure(state="normal")
            self.state_label.configure(text="Đã xác thực API • "+profile["full_name"],text_color="#15803D")
            self.on_resource(self.resource.get())
            self.load()
        except ApiError as exc:
            try:
                self.client.logout()
            except ApiError:
                pass
            self._clear()
            self.state_label.configure(text=str(exc),text_color="#DC2626")

    def disconnect(self):
        try:
            self.client.logout()
            self.state_label.configure(text="Đã ngắt kết nối API",text_color=SLATE)
        except ApiError:
            self.state_label.configure(text="Đã xóa phiên cục bộ; phiên máy chủ sẽ hết hạn.",text_color=SLATE)
        self._clear()

    def load(self):
        if not self.client.token:
            return
        name=self.resource.get()
        key=self.keyword.get().strip()
        section_id=self.section_ids.get(self.section.get())
        summary=""
        try:
            if name=="Sinh viên":
                rows=self.client.students(key)
            elif name=="Lớp học phần":
                rows=self.client.sections(key)
            elif name=="Đăng ký học phần":
                rows=self.client.enrollments(key)
            elif name=="Bảng điểm":
                if section_id is None:
                    self.tree.delete(*self.tree.get_children())
                    self.result.configure(text="Chọn một lớp học phần để xem bảng điểm.")
                    return
                rows=self.client.grades(section_id,key)
            else:
                report=self.client.report(section_id=section_id,keyword=key)
                rows=report["rows"]
                stats=report["stats"]
                summary=f" | Đạt: {stats['passed']} | Không đạt: {stats['failed']} | Có tổng kết: {stats['completed']}"
            self.configure_table(name)
            spec=COLUMNS[name]
            for row in rows:
                vals=[]
                for col,_,_ in spec:
                    value=row.get(col)
                    if col=="is_active":
                        value="Có" if value else "Không"
                    vals.append("—" if value is None else value)
                self.tree.insert("","end",values=vals)
            self.result.configure(text=f"HTTP 200 • {len(rows)} kết quả{summary}")
        except ApiError as exc:
            self.tree.delete(*self.tree.get_children())
            if exc.status==401:
                self._clear()
            self.result.configure(text=str(exc))
            self.state_label.configure(text="Yêu cầu API thất bại",text_color="#DC2626")

    def destroy(self):
        # Không chặn luồng đóng giao diện bằng thêm request mạng.
        # Token chỉ nằm trong RAM và tự hết hạn sau 30 phút.
        self.client.close()
        super().destroy()
