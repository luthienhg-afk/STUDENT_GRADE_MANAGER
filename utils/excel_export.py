"""Xuất báo cáo Excel có sheet thống kê và bảng điểm chi tiết."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter
from decimal import Decimal

NAVY = "17365D"
BLUE = "2563EB"
PALE = "E8F0FA"
GREEN = "DCFCE7"
RED = "FEE2E2"
GRAY = "F1F5F9"


def _set(sheet, row, col, value):
    cell = sheet.cell(row, col)
    if isinstance(value, Decimal):
        cell.value = float(value)
    elif isinstance(value, str):
        # không để chuỗi do người dùng nhập được hiểu là công thức Excel
        cell.value = value
        cell.data_type = "s"
    else:
        cell.value = value
    return cell


def _header(sheet, row, titles):
    for col, title in enumerate(titles, 1):
        cell = _set(sheet, row, col, title)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    sheet.row_dimensions[row].height = 28


def _title(sheet, text, last_col):
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    cell = _set(sheet, 1, 1, text)
    cell.font = Font(name="Calibri", size=18, bold=True, color=NAVY)
    cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 36


def write_excel(path, report):
    wb = Workbook()
    summary = wb.active
    summary.title = "Thống kê"
    _title(summary, "BÁO CÁO THỐNG KÊ ĐIỂM THI", 6)
    _set(summary, 2, 1, "Thời gian xuất")
    _set(summary, 2, 2, report["generated_at"].strftime("%d/%m/%Y %H:%M"))
    _set(summary, 3, 1, "Người xuất")
    _set(summary, 3, 2, report["generated_by"])
    for r, (key, value) in enumerate(report["filters"].items(), 4):
        _set(summary, r, 1, key)
        _set(summary, r, 2, value)
    for row in range(2, 8):
        summary.cell(row, 1).font = Font(bold=True, color=NAVY)
    stats = report["stats"]
    _header(summary, 9, ["Chỉ tiêu", "Giá trị"])
    metrics = [
        ("Lượt đăng ký học phần", stats["total"]),
        ("Sinh viên riêng biệt", stats["students"]),
        ("Đã có điểm tổng kết", stats["completed"]),
        ("Chưa đủ điểm", stats["pending"]),
        ("Đạt", stats["passed"]),
        ("Không đạt", stats["failed"]),
        ("Tỷ lệ đạt (trên số đã có tổng kết)", stats["pass_rate"]/100 if stats["pass_rate"] is not None else None),
        ("Điểm trung bình", stats["average"]),
        ("Điểm cao nhất", stats["maximum"]),
        ("Điểm thấp nhất", stats["minimum"]),
    ]
    for r, (label, value) in enumerate(metrics, 10):
        _set(summary, r, 1, label)
        c = _set(summary, r, 2, value)
        if r == 16:
            c.number_format = "0.00%"
        elif r >= 17:
            c.number_format = "0.00"
        if r % 2 == 0:
            for col in (1, 2):
                summary.cell(r, col).fill = PatternFill("solid", fgColor=PALE)
    _header(summary, 21, ["Điểm chữ", "Số lượt"])
    for r, (letter, count) in enumerate(stats["distribution"].items(), 22):
        _set(summary, r, 1, letter)
        _set(summary, r, 2, count)
    chart = BarChart()
    chart.title = "Phân bố điểm chữ"
    chart.y_axis.title = "Số lượt có điểm tổng kết"
    chart.add_data(Reference(summary,min_col=2,min_row=21,max_row=26),titles_from_data=True)
    chart.set_categories(Reference(summary,min_col=1,min_row=22,max_row=26))
    chart.width, chart.height = 20, 10
    chart.legend = None
    summary.add_chart(chart,"D10")
    summary.column_dimensions["A"].width = 40
    summary.column_dimensions["B"].width = 45
    summary.column_dimensions["C"].width = 4
    summary.freeze_panes = "A10"
    summary.sheet_view.showGridLines = False

    detail = wb.create_sheet("Bảng điểm")
    headers = ["STT","Mã SV","Họ và tên","Lớp SV","Mã học phần","Môn học","Học kỳ","Năm học",
               "Giảng viên","Chuyên cần (10%)","Giữa kỳ (30%)","Cuối kỳ (60%)",
               "Tổng kết","Điểm chữ","Kết quả","Ghi chú"]
    _title(detail, "BẢNG ĐIỂM SINH VIÊN", len(headers))
    _set(detail, 2, 1, "Điểm trống: chưa nhập. Tổng kết do MySQL tính.")
    _header(detail, 4, headers)
    for i, row in enumerate(report["rows"], 1):
        values = (i,row["student_code"],row["full_name"],row["class_code"],row["section_code"],row["subject_name"],
                  row["semester_name"],row["academic_year"],row["lecturer_name"] or "Chưa phân công",
                  row["attendance_score"],row["midterm_score"],row["final_score"],row["total_score"],
                  row["grade_letter"] if row["total_score"] is not None else None,row["result"],row["note"])
        for col,value in enumerate(values,1):
            cell = _set(detail,4+i,col,value)
            cell.alignment = Alignment(vertical="center",horizontal="center" if col in (1,2,4,5,10,11,12,13,14,15) else "left",wrap_text=col in (3,6,7,9,16))
            if i % 2 == 0:
                cell.fill = PatternFill("solid",fgColor=GRAY)
            if 10 <= col <= 13:
                cell.number_format = "0.00"
        result = detail.cell(4+i,15)
        result.fill = PatternFill("solid",fgColor=GREEN if row["result"] == "Đạt" else RED if row["result"] == "Không đạt" else GRAY)
        detail.row_dimensions[4+i].height = 28
    widths = [8,14,27,13,17,28,16,15,24,15,15,15,14,12,18,40]
    for i,width in enumerate(widths,1):
        detail.column_dimensions[get_column_letter(i)].width = width
    detail.freeze_panes = "C5"
    detail.auto_filter.ref = f"A4:P{max(4,4+len(report['rows']))}"
    detail.sheet_view.showGridLines = False
    wb.save(path)
    wb.close()
