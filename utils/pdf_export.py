"""Xuất PDF Unicode (tiếng Việt), phân trang và lặp tiêu đề bảng."""
import os
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, Table, TableStyle


def _fonts():
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    linux = Path("/usr/share/fonts/truetype/dejavu")
    assets = Path(__file__).resolve().parents[1] / "assets/fonts"
    for regular, bold in ((windows/"arial.ttf", windows/"arialbd.ttf"),
                          (windows/"segoeui.ttf", windows/"segoeuib.ttf"),
                          (assets/"DejaVuSans.ttf", assets/"DejaVuSans-Bold.ttf"),
                          (linux/"DejaVuSans.ttf", linux/"DejaVuSans-Bold.ttf")):
        if regular.is_file() and bold.is_file():
            pdfmetrics.registerFont(TTFont("GradeReport", str(regular)))
            pdfmetrics.registerFont(TTFont("GradeReportBold", str(bold)))
            return
    raise ValueError("Không tìm thấy font Unicode Arial, Segoe UI hoặc DejaVu Sans để xuất PDF tiếng Việt.")


def _score(value):
    return "—" if value is None else f"{value:.2f}"


def write_pdf(path, report):
    _fonts()
    navy = colors.HexColor("#17365D")
    pale = colors.HexColor("#F1F5F9")
    body = ParagraphStyle("body", fontName="GradeReport", fontSize=9, leading=12, textColor=navy)
    small = ParagraphStyle("small", parent=body, fontSize=8, leading=10, splitLongWords=1)
    title = ParagraphStyle("title", parent=body, fontName="GradeReportBold", fontSize=19, leading=24)
    heading = ParagraphStyle("heading", parent=body, fontName="GradeReportBold", fontSize=12, leading=16)
    header = ParagraphStyle("header", parent=small, fontName="GradeReportBold", textColor=colors.white)
    def p(value, style=body):
        return Paragraph(escape("—" if value is None else str(value)).replace("\n", "<br/>"), style)
    def table_style():
        return TableStyle([
            ("BACKGROUND",(0,0),(-1,0),navy),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,pale]),
            ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#CBD5E1")),
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("TOPPADDING",(0,0),(-1,-1),5),
            ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ])
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=30, rightMargin=30,
                            topMargin=28, bottomMargin=35, title="Báo cáo thống kê điểm thi")
    story = [p("BÁO CÁO THỐNG KÊ ĐIỂM THI", title), Spacer(1,8),
             p(f"Thời gian: {report['generated_at']:%d/%m/%Y %H:%M}   |   Người xuất: {report['generated_by']}")]
    for key, value in report["filters"].items():
        story.append(p(f"{key}: {value}"))
    s = report["stats"]
    rate = "—" if s["pass_rate"] is None else f"{s['pass_rate']:.2f}%"
    story.extend([Spacer(1,10),p("Tổng hợp kết quả",heading),Spacer(1,4)])
    metrics = [
        [p(t,header) for t in ("Lượt đăng ký","Sinh viên","Có tổng kết","Chưa đủ điểm","Đạt","Không đạt","Tỷ lệ đạt","Điểm TB","Cao nhất","Thấp nhất")],
        [p(v) for v in (s["total"],s["students"],s["completed"],s["pending"],s["passed"],s["failed"],rate,_score(s["average"]),_score(s["maximum"]),_score(s["minimum"]))]
    ]
    summary = Table(metrics,colWidths=[83,70,80,85,55,75,72,72,72,72],hAlign="LEFT")
    summary.setStyle(table_style())
    story.extend([summary,Spacer(1,5),
                  p("Phân bố điểm chữ: " + "  |  ".join(f"{k}: {v}" for k,v in s["distribution"].items())),
                  p("Tỷ lệ đạt và điểm trung bình chỉ tính các lượt đã có điểm tổng kết.",small),
                  Spacer(1,10),p("Bảng điểm chi tiết",heading),Spacer(1,4)])
    if report["rows"]:
        data = [[p(t,header) for t in ("STT","Mã SV","Họ và tên","Lớp SV","Mã HP","Môn học","Học kỳ / năm","CC 10%","GK 30%","CK 60%","Tổng","Chữ","Kết quả")]]
        for i,r in enumerate(report["rows"],1):
            vals = (i,r["student_code"],r["full_name"],r["class_code"],r["section_code"],r["subject_name"],
                    f"{r['semester_name']} / {r['academic_year']}",_score(r["attendance_score"]),
                    _score(r["midterm_score"]),_score(r["final_score"]),_score(r["total_score"]),
                    r["grade_letter"],r["result"])
            data.append([p(v,small) for v in vals])
        detail = LongTable(data,colWidths=[33,59,102,51,63,100,87,42,42,42,44,33,68],
                           repeatRows=1,hAlign="LEFT")
        detail.setStyle(table_style())
        story.extend([detail,Spacer(1,5),p("Ghi chú và tên giảng viên đầy đủ có trong báo cáo Excel.",small)])
    else:
        story.append(p("Không có dữ liệu theo bộ lọc đã chọn."))
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("GradeReport",8)
        canvas.setFillColor(navy)
        canvas.drawString(30,18,"STUDENT GRADE MANAGER")
        canvas.drawRightString(doc.pagesize[0]-30,18,f"Trang {doc.page}")
        canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
