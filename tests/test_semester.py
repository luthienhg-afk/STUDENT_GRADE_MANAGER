"""Unit test cho quan ly hoc ky - khong ghi du lieu MySQL."""
import unittest
from datetime import date
from unittest.mock import patch
from services import catalog_service as service


class TestSemester(unittest.TestCase):
    def setUp(self):
        self.admin = {"role_name": "ADMIN"}
        self.lecturer = {"role_name": "LECTURER"}
        self.data = {"semester_name": "Học kỳ 1", "academic_year": "2027-2028",
                     "start_date": "2027-09-01", "end_date": "2027-12-31"}

    def test_valid_data(self):
        self.assertEqual(service.validate("semesters", self.data),
                         ("Học kỳ 1", "2027-2028", date(2027, 9, 1), date(2027, 12, 31)))

    def test_empty_name(self):
        with self.assertRaises(ValueError):
            service.validate("semesters", dict(self.data, semester_name=" "))

    def test_invalid_year(self):
        for value in ("2027", "2028-2027", "2027-2029"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                service.validate("semesters", dict(self.data, academic_year=value))

    def test_invalid_date(self):
        for value in ("2027-02-30", "01/09/2027", "20270901"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                service.validate("semesters", dict(self.data, start_date=value))

    def test_end_before_start(self):
        with self.assertRaises(ValueError):
            service.validate("semesters", dict(self.data, end_date="2027-08-01"))

    def test_optional_dates(self):
        self.assertEqual(service.validate("semesters", dict(self.data, start_date="", end_date=""))[-2:], (None, None))
        with self.assertRaises(ValueError):
            service.validate("semesters", dict(self.data, end_date=""))

    def test_admin_add(self):
        with patch.object(service.repo, "add_item", return_value=1) as add:
            self.assertEqual(service.add_item(self.admin, "semesters", self.data), 1)
            add.assert_called_once_with("semesters", service.validate("semesters", self.data))

    def test_lecturer_mutation_denied(self):
        for func, args in [(service.add_item, (self.lecturer, "semesters", self.data)),
                           (service.update_item, (self.lecturer, "semesters", 1, self.data)),
                           (service.delete_item, (self.lecturer, "semesters", 1))]:
            with self.assertRaises(PermissionError):
                func(*args)

    def test_lecturer_read(self):
        with patch.object(service.repo, "list_items", return_value=[]) as read:
            self.assertEqual(service.list_items(self.lecturer, "semesters", "2027"), [])
            read.assert_called_once_with("semesters", "2027")

    def test_class_subject_regression(self):
        self.assertEqual(service.validate("classes", {"class_code":"CNTT01","class_name":"CNTT",
                                                      "major":"","academic_year":"2025-2029"}),
                         ("CNTT01","CNTT",None,"2025-2029"))
        self.assertEqual(service.validate("subjects", {"subject_code":"PYTHON","subject_name":"Python",
                                                       "credits":"3","description":""}),
                         ("PYTHON","Python",3,None))


if __name__ == "__main__":
    unittest.main()
