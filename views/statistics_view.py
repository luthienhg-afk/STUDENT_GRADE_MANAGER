"""Giao diện thống kê điểm và xuất báo cáo."""
from datetime import datetime
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk
from mysql.connector import Error
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from services import report_service as service

NAVY = "#17365D"
BLUE = "#2563EB"
ALL = "Tất cả"


def show_score(value):
    return "—" if value is None else f"{value:.2f}"


class StatisticsView(ctk.CTkFrame):
    def __init__(self, master, user):
        super().__init__(master, fg_color="#F1F5F9", corner_radius=0)
        self.user = user
        self.sections = []
        self.maps = {}
        self.applied_filters = None
        self.pack(fill="both", expand=True)
        self.build()
        self.refresh()

    def build(self):
        ctk.CTkLabel(self,text="Thống kê & báo cáo",font=("Arial",28,"bold"),text_color=NAVY).pack(anchor="w",padx=24,pady=(18,2))
        ctk.CTkLabel(self,text="Kết quả học tập theo học kỳ, môn học và lớp học phần",text_color="#64748B").pack(anchor="w",padx=24,pady=(0,12))
        filters = ctk.CTkFrame(self,fg_color="white",corner_radius=10)
        filters.pack(fill="x",padx=20,pady=(0,8))
        self.combos = {}
        for i,(name,label) in enumerate((("semester_id","Học kỳ"),("subject_id","Môn học"),("section_id","Lớp học phần"))):
            filters.grid_columnconfigure(i,weight=1)
            ctk.CTkLabel(filters,text=label,text_color=NAVY).grid(row=0,column=i,sticky="w",padx=10,pady=(7,0))
            combo = ctk.CTkComboBox(filters,values=[ALL],state="readonly",command=self.change_filter)
            combo.grid(row=1,column=i,sticky="ew",padx=10,pady=(0,8))
            combo.set(ALL)
            self.combos[name] = combo
        self.search = ctk.CTkEntry(filters,placeholder_text="Tìm mã SV, họ tên, lớp sinh viên...")
        self.search.grid(row=2,column=0,columnspan=2,sticky="ew",padx=10,pady=(0,10))
        self.search.bind("<Return>",lambda event: self.load())
        actions = ctk.CTkFrame(filters,fg_color="transparent")
        actions.grid(row=2,column=2,sticky="ew",padx=10,pady=(0,10))
        ctk.CTkButton(actions,text="Lọc",width=70,command=self.load,fg_color=BLUE).pack(side="left",expand=True,fill="x",padx=(0,4))
        ctk.CTkButton(actions,text="Làm mới",width=85,command=self.refresh,fg_color="#64748B").pack(side="left",expand=True,fill="x")
        cards = ctk.CTkFrame(self,fg_color="transparent")
        cards.pack(fill="x",padx=20)
        self.metrics = {}
        for i,(key,label,color) in enumerate((("total","Lượt đăng ký",BLUE),("completed","Có tổng kết","#0D9488"),("passed","Đạt","#15803D"),("failed","Không đạt","#DC2626"))):
            cards.grid_columnconfigure(i,weight=1)
            card = ctk.CTkFrame(cards,fg_color="white",corner_radius=10)
            card.grid(row=0,column=i,sticky="ew",padx=3,pady=3)
            ctk.CTkLabel(card,text=label,text_color="#64748B",font=("Arial",13)).pack(anchor="w",padx=10,pady=(8,0))
            self.metrics[key] = ctk.CTkLabel(card,text="—",text_color=color,font=("Arial",26,"bold"))
            self.metrics[key].pack(anchor="w",padx=10,pady=(0,6))
        self.summary = ctk.CTkLabel(self,text="",text_color=NAVY,font=("Arial",13),wraplength=900,justify="left")
        self.summary.pack(anchor="w",padx=24,pady=(6,4))
        footer = ctk.CTkFrame(self,fg_color="transparent")
        footer.pack(side="bottom",fill="x",padx=20,pady=(4,10))
        self.status = ctk.CTkLabel(footer,text="",text_color="#64748B")
        self.status.pack(side="left")
        self.pdf_button = ctk.CTkButton(footer,text="Xuất PDF",width=105,fg_color="#B45309",command=lambda:self.export("pdf"),state="disabled")
        self.pdf_button.pack(side="right",padx=4)
        self.excel_button = ctk.CTkButton(footer,text="Xuất Excel",width=110,fg_color="#15803D",command=lambda:self.export("xlsx"),state="disabled")
        self.excel_button.pack(side="right",padx=4)
        # Hai nút chuyển trang, thay cho segmented button mặc định.
        tabs = ctk.CTkFrame(self,fg_color="white",corner_radius=12)
        tabs.pack(fill="both",expand=True,padx=20,pady=(0,3))

        tab_bar = ctk.CTkFrame(tabs,fg_color="transparent")
        tab_bar.pack(fill="x",padx=16,pady=(12,8))

        tab_body = ctk.CTkFrame(tabs,fg_color="white",corner_radius=0)
        tab_body.pack(fill="both",expand=True,padx=14,pady=(0,12))
        tab_body.grid_rowconfigure(0,weight=1)
        tab_body.grid_columnconfigure(0,weight=1)

        tab_chart = ctk.CTkFrame(tab_body,fg_color="white",corner_radius=0)
        tab_table = ctk.CTkFrame(tab_body,fg_color="white",corner_radius=0)
        tab_pages = {"chart": tab_chart, "table": tab_table}
        tab_buttons = {}

        def select_report_tab(key):
            for name, page in tab_pages.items():
                if name == key:
                    page.grid(row=0,column=0,sticky="nsew")
                else:
                    page.grid_remove()
            for name, button in tab_buttons.items():
                active = name == key
                button.configure(
                    fg_color=BLUE if active else "#EFF6FF",
                    hover_color="#1D4ED8" if active else "#DBEAFE",
                    text_color="white" if active else NAVY,
                    border_color=BLUE if active else "#D6E3F4",
                )

        for key, label, width in (
            ("chart", "Biểu đồ", 138),
            ("table", "Bảng điểm chi tiết", 190),
        ):
            button = ctk.CTkButton(
                tab_bar,
                text=label,
                width=width,
                height=36,
                corner_radius=9,
                border_width=1,
                font=("Arial",14,"bold"),
                command=lambda name=key: select_report_tab(name),
            )
            button.pack(side="left",padx=(0,8))
            tab_buttons[key] = button

        select_report_tab("chart")
        self.fig = Figure(figsize=(6,3),dpi=100,facecolor="white")
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig,master=tab_chart)
        self.canvas.get_tk_widget().pack(fill="both",expand=True)
        columns = ("code","name","class","section","subject","semester","cc","gk","ck","total","letter","result")
        labels = ("Mã SV","Họ và tên","Lớp SV","Mã học phần","Môn học","Học kỳ / năm","CC","GK","CK","Tổng","Chữ","Kết quả")
        widths = (90,170,90,115,160,150,55,55,55,65,55,100)
        tableframe = ttk.Frame(tab_table)
        tableframe.pack(fill="both",expand=True)
        self.tree = ttk.Treeview(tableframe,columns=columns,show="headings")
        for col,label,width in zip(columns,labels,widths):
            self.tree.heading(col,text=label)
            self.tree.column(col,width=width,minwidth=40,anchor="w" if col in ("name","subject","semester") else "center",stretch=False)
        sy = ttk.Scrollbar(tableframe,orient="vertical",command=self.tree.yview)
        sx = ttk.Scrollbar(tableframe,orient="horizontal",command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        tableframe.grid_columnconfigure(0,weight=1)
        tableframe.grid_rowconfigure(0,weight=1)
        self.tree.grid(row=0,column=0,sticky="nsew")
        sy.grid(row=0,column=1,sticky="ns")
        sx.grid(row=1,column=0,sticky="ew")
        self.tree.tag_configure("passed",foreground="#15803D")
        self.tree.tag_configure("failed",foreground="#B91C1C")

    def options(self,name,rows,format_label):
        combo = self.combos[name]
        selected = self.maps.get(name,{}).get(combo.get())
        by_id = {row[name]:format_label(row) for row in rows}
        # Gắn ID để phân biệt nếu dữ liệu có nhãn trùng nhau.
        mapping = {ALL:None}
        for id_, label in by_id.items():
            mapping[f"{label} [#{id_}]"] = id_
        self.maps[name] = mapping
        combo.configure(values=list(mapping))
        combo.set(next((label for label,id_ in mapping.items() if id_ == selected),ALL))

    def update_sections(self):
        semester = self.maps.get("semester_id",{}).get(self.combos["semester_id"].get())
        subject = self.maps.get("subject_id",{}).get(self.combos["subject_id"].get())
        rows = [r for r in self.sections if (semester is None or r["semester_id"] == semester)
                and (subject is None or r["subject_id"] == subject)]
        self.options("section_id",rows,lambda r:f"{r['section_code']} - {r['section_name']}")

    def refresh(self):
        try:
            self.sections = service.filter_options(self.user)
            self.maps = {}
            self.search.delete(0,"end")
            self.options("semester_id",self.sections,lambda r:f"{r['semester_name']} ({r['academic_year']})")
            self.options("subject_id",self.sections,lambda r:f"{r['subject_code']} - {r['subject_name']}")
            self.update_sections()
            self.load()
        except (Error,ValueError,PermissionError) as exc:
            self.clear()
            messagebox.showerror("Không thể tải bộ lọc",str(exc),parent=self)

    def change_filter(self,_choice):
        self.update_sections()
        self.load()

    def load(self):
        filters = {name:self.maps.get(name,{}).get(combo.get()) for name,combo in self.combos.items()}
        filters["keyword"] = self.search.get().strip()
        try:
            report = service.build_report(self.user,**filters)
            self.render(report)
            self.applied_filters = filters
            self.excel_button.configure(state="normal")
            self.pdf_button.configure(state="normal")
        except (Error,ValueError,PermissionError) as exc:
            self.clear()
            messagebox.showerror("Không thể tải báo cáo",str(exc),parent=self)

    def clear(self):
        self.applied_filters = None
        self.excel_button.configure(state="disabled")
        self.pdf_button.configure(state="disabled")
        for label in self.metrics.values():
            label.configure(text="—")
        self.summary.configure(text="")
        self.status.configure(text="Không có báo cáo đang xem")
        self.tree.delete(*self.tree.get_children())
        self.ax.clear()
        self.ax.set_axis_off()
        self.canvas.draw_idle()

    def render(self,report):
        s = report["stats"]
        for key,label in self.metrics.items():
            label.configure(text=str(s[key]))
        rate = "—" if s["pass_rate"] is None else f"{s['pass_rate']:.2f}%"
        self.summary.configure(text=f"Sinh viên: {s['students']}  |  Chưa đủ điểm: {s['pending']}  |  Tỷ lệ đạt: {rate}  |  TB: {show_score(s['average'])}  |  Cao nhất: {show_score(s['maximum'])}  |  Thấp nhất: {show_score(s['minimum'])}")
        self.status.configure(text=f"{len(report['rows'])} lượt đăng ký • Tỷ lệ đạt tính trên số đã có tổng kết")
        self.tree.delete(*self.tree.get_children())
        for r in report["rows"]:
            values = (r["student_code"],r["full_name"],r["class_code"],r["section_code"],r["subject_name"],
                      f"{r['semester_name']} / {r['academic_year']}",show_score(r["attendance_score"]),
                      show_score(r["midterm_score"]),show_score(r["final_score"]),show_score(r["total_score"]),
                      r["grade_letter"],r["result"])
            tag = "passed" if r["result"]=="Đạt" else "failed" if r["result"]=="Không đạt" else ""
            self.tree.insert("","end",values=values,tags=(tag,))
        self.ax.clear()
        if s["completed"]:
            self.ax.set_axis_on()
            values = list(s["distribution"].values())
            bars = self.ax.bar(list(s["distribution"]),values,color=["#15803D","#0D9488",BLUE,"#D97706","#DC2626"],width=0.62)
            self.ax.bar_label(bars,padding=3)
            self.ax.set_ylim(0,max(values)*1.22+0.3)
            from matplotlib.ticker import MaxNLocator
            self.ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            self.ax.set_title("Phân bố điểm chữ")
            self.ax.set_ylabel("Lượt có điểm tổng kết")
            self.ax.set_xlabel("Điểm chữ")
            self.ax.spines[["top","right"]].set_visible(False)
        else:
            self.ax.set_axis_off()
            self.ax.text(0.5,0.5,"Chưa có điểm tổng kết theo bộ lọc",ha="center",va="center",transform=self.ax.transAxes)
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def export(self,extension):
        if self.applied_filters is None:
            return
        if self.search.get().strip() != self.applied_filters["keyword"]:
            messagebox.showinfo("Bộ lọc","Hãy nhấn Lọc trước khi xuất báo cáo.",parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self,defaultextension="."+extension,
            filetypes=[("Excel" if extension=="xlsx" else "PDF","*."+extension)],
            initialfile=f"Bao_cao_diem_{datetime.now():%Y%m%d_%H%M%S}.{extension}",
            initialdir=str(Path.cwd()))
        if not path:
            return
        try:
            function = service.export_excel if extension=="xlsx" else service.export_pdf
            report = function(self.user,path,**self.applied_filters)
            self.render(report)
            messagebox.showinfo("Xuất báo cáo",f"Đã lưu báo cáo:\n{path}",parent=self)
        except (Error,PermissionError) as exc:
            self.clear()
            messagebox.showerror("Không thể xuất báo cáo",str(exc),parent=self)
        except (OSError,ValueError,ImportError) as exc:
            messagebox.showerror("Không thể xuất báo cáo",str(exc),parent=self)
