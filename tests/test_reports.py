"""Kiểm thử báo cáo, không kết nối hay thay đổi MySQL thật."""
import unittest
from unittest.mock import patch
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from services import report_service as service
from repositories import report_repository as repo

D = Decimal
ADMIN = {"user_id":1,"username":"admin","role_name":"ADMIN"}
LECTURER = {"user_id":2,"username":"lecturer","role_name":"LECTURER"}
S1 = {"section_id":3,"section_code":"HP01","section_name":"Lập trình 01",
      "semester_id":4,"semester_name":"Học kỳ 1","academic_year":"2026-2027",
      "subject_id":5,"subject_code":"PY01","subject_name":"Lập trình Python","lecturer_id":2}
S2 = dict(S1,section_id=9,section_code="HP09",semester_id=7,semester_name="Học kỳ 2",lecturer_id=8)


def row(total=None,student_id=1,grade_id=1,**kwargs):
    r = {"enrollment_id":student_id,"student_id":student_id,"student_code":f"SV{student_id:03}",
         "full_name":"Nguyễn Văn An","class_code":"CNTT01","section_code":"HP01",
         "section_name":"Lập trình 01","subject_name":"Lập trình Python","semester_name":"Học kỳ 1",
         "academic_year":"2026-2027","lecturer_name":"Trần Minh Anh","grade_id":grade_id,
         "attendance_score":D(total) if total is not None else None,
         "midterm_score":D(total) if total is not None else None,"final_score":D(total) if total is not None else None,
         "total_score":D(total) if total is not None else None,"note":None}
    r.update(kwargs)
    return r


class TestReports(unittest.TestCase):
    def test_empty(self):
        stats = service.calculate_statistics([])
        self.assertEqual(stats["total"],0)
        self.assertIsNone(stats["pass_rate"])
        self.assertIsNone(stats["average"])

    def test_zero_not_pending(self):
        s = service.calculate_statistics([row("0"),row(None)])
        self.assertEqual((s["completed"],s["failed"],s["pending"]),(1,1,1))
        self.assertEqual(s["minimum"],D("0"))
        self.assertEqual(s["pass_rate"],D("0"))

    def test_pending_only(self):
        s = service.calculate_statistics([row(None),row(None,grade_id=None)])
        self.assertEqual(s["pending"],2)
        self.assertIsNone(s["pass_rate"])

    def test_pass_denominator(self):
        s = service.calculate_statistics([row("8"),row("4"),row("2"),row(None)])
        self.assertEqual(s["pass_rate"],D("66.67"))
        self.assertEqual(s["average"],D("4.67"))

    def test_letters(self):
        scores = ["8.50","7","5.50","4","3.99","10","0"]
        s = service.calculate_statistics([row(n) for n in scores])
        self.assertEqual(s["distribution"],{"A":2,"B":1,"C":1,"D":1,"F":2})
        self.assertEqual(s["passed"],5)

    def test_distinct_students(self):
        s = service.calculate_statistics([row("6",1),row("8",1),row("6",2)])
        self.assertEqual((s["total"],s["students"]),(3,2))

    def test_admin_scope(self):
        with patch.object(service,"require_user",return_value="ADMIN"),patch.object(service,"get_sections",return_value=[S1,S2]) as sections,patch.object(repo,"list_report_rows",return_value=[row("8")]) as read:
            report = service.build_report(ADMIN,4,5,3,"  SV001  ")
            sections.assert_called_once_with("",None)
            read.assert_called_once_with(4,5,3,"SV001",None)
            self.assertEqual(report["rows"][0]["grade_letter"],"B")

    def test_lecturer_scope(self):
        with patch.object(service,"require_user",return_value="LECTURER"),patch.object(service,"get_sections",return_value=[S1]) as sections,patch.object(repo,"list_report_rows",return_value=[]) as read:
            service.build_report(LECTURER)
            sections.assert_called_once_with("",2)
            read.assert_called_once_with(None,None,None,"",2)

    def test_options_scope(self):
        with patch.object(service,"require_user",return_value="LECTURER"),patch.object(service,"get_sections",return_value=[S1]) as sections:
            self.assertEqual(service.filter_options(LECTURER),[S1])
            sections.assert_called_once_with("",2)

    def test_invalid_filters(self):
        with patch.object(service,"require_user",return_value="LECTURER"),patch.object(service,"get_sections",return_value=[S1]),patch.object(repo,"list_report_rows") as read:
            for filters in [{"section_id":9},{"semester_id":7},{"subject_id":9},{"section_id":True},{"section_id":"3"}]:
                with self.subTest(filters=filters),self.assertRaises(ValueError):
                    service.build_report(LECTURER,**filters)
            read.assert_not_called()

    def test_mismatched_filters(self):
        with patch.object(service,"require_user",return_value="ADMIN"),patch.object(service,"get_sections",return_value=[S1,S2]),patch.object(repo,"list_report_rows") as read:
            with self.assertRaises(ValueError):
                service.build_report(ADMIN,semester_id=7,section_id=3)
            read.assert_not_called()

    def test_missing_grade_status(self):
        with patch.object(service,"require_user",return_value="ADMIN"),patch.object(service,"get_sections",return_value=[S1]),patch.object(repo,"list_report_rows",return_value=[row(None,grade_id=None),row(None,grade_id=4)]):
            report = service.build_report(ADMIN)
            self.assertEqual([r["result"] for r in report["rows"]],["Chưa nhập","Chưa đủ điểm"])

    def test_sql_params(self):
        with patch.object(repo,"fetch_all",return_value=[]) as read:
            repo.list_report_rows(4,5,3,"' OR 1=1 --",2)
            sql,params = read.call_args.args
            self.assertIn("cs.lecturer_id = %s",sql)
            self.assertEqual(params[:4],(4,5,3,2))
            self.assertNotIn("' OR 1=1 --",sql)
            self.assertEqual(len(params),7)

    def test_export_denied(self):
        with TemporaryDirectory() as temp,patch.object(service,"require_user",side_effect=PermissionError):
            for extension,method in [("xlsx",service.export_excel),("pdf",service.export_pdf)]:
                path = Path(temp)/("denied."+extension)
                with self.assertRaises(PermissionError):
                    method(LECTURER,path)
                self.assertFalse(path.exists())

    def test_real_excel(self):
        from openpyxl import load_workbook
        rows = [row("0",note="=1+1"),row(None,2,grade_id=None)]
        with TemporaryDirectory() as temp,patch.object(service,"require_user",return_value="ADMIN"),patch.object(service,"get_sections",return_value=[S1]),patch.object(repo,"list_report_rows",return_value=rows):
            path = Path(temp)/"report.xlsx"
            service.export_excel(ADMIN,path)
            wb = load_workbook(path)
            try:
                self.assertEqual(wb.sheetnames,["Thống kê","Bảng điểm"])
                sheet = wb["Bảng điểm"]
                self.assertEqual(sheet["M5"].value,0)
                self.assertIsNone(sheet["M6"].value)
                self.assertEqual(sheet["P5"].value,"=1+1")
                self.assertEqual(sheet["P5"].data_type,"s")
                self.assertEqual(wb["Thống kê"]["B16"].value,0)
                self.assertEqual(sheet["C5"].value,"Nguyễn Văn An")
            finally:
                wb.close()

    def test_real_pdf(self):
        rows = [row("8.5",i,full_name="Nguyễn Văn An & Trần Thị Hà") for i in range(1,65)]
        with TemporaryDirectory() as temp,patch.object(service,"require_user",return_value="LECTURER"),patch.object(service,"get_sections",return_value=[S1]),patch.object(repo,"list_report_rows",return_value=rows):
            path = Path(temp)/"report.pdf"
            service.export_pdf(LECTURER,path)
            self.assertEqual(path.read_bytes()[:4],b"%PDF")
            self.assertGreater(path.stat().st_size,10000)

    def test_empty_pdf(self):
        with TemporaryDirectory() as temp,patch.object(service,"require_user",return_value="ADMIN"),patch.object(service,"get_sections",return_value=[]),patch.object(repo,"list_report_rows",return_value=[]):
            path = Path(temp)/"empty.pdf"
            service.export_pdf(ADMIN,path)
            self.assertEqual(path.read_bytes()[:4],b"%PDF")


if __name__=="__main__":
    unittest.main()
