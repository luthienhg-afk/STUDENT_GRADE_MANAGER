"""Unit tests phan cong lop hoc phan va dang ky (mock repository)."""
import unittest
from unittest.mock import patch
from services import academic_service as service


class TestAcademic(unittest.TestCase):
    def setUp(self):
        self.admin = {"user_id": 1, "role_name": "ADMIN"}
        self.lecturer = {"user_id": 2, "role_name": "LECTURER"}
        self.data = {"section_code": "PYTHON02", "section_name": "Lập trình Python - nhóm 02",
                     "subject_id": 1, "semester_id": 1, "lecturer_id": 2}
        self.reg = {"student_id": 6, "section_id": 3}
        actors = patch.object(service, "get_actor", side_effect=lambda uid: {
            "role_name": "ADMIN" if uid == 1 else "LECTURER", "is_active": True})
        actors.start()
        self.addCleanup(actors.stop)
        for name, retval in [
            ("get_lecturer", {"user_id": 2, "is_active": True}),
            ("get_student", {"student_id": 6, "is_active": True}),
            ("get_section", dict(self.data, section_id=3, enrollment_count=0)),
            ("get_enrollment", {"enrollment_id": 9, "student_id": 6, "section_id": 3, "grade_id": None}),
        ]:
            m = patch.object(service.repo, name, return_value=retval)
            m.start()
            self.addCleanup(m.stop)

    def test_admin_section_list(self):
        with patch.object(service.repo, "list_sections", return_value=[]) as read:
            self.assertEqual(service.list_sections(self.admin, " Python "), [])
            read.assert_called_once_with("Python", None)

    def test_lecturer_sections_scoped(self):
        with patch.object(service.repo, "list_sections", return_value=[]) as read:
            service.list_sections(self.lecturer, "")
            read.assert_called_once_with("", 2)

    def test_admin_enrollment_list(self):
        with patch.object(service.repo, "list_enrollments", return_value=[]) as read:
            service.list_enrollments(self.admin, "SV006")
            read.assert_called_once_with("SV006", None)

    def test_lecturer_enrollment_scope(self):
        with patch.object(service.repo, "list_enrollments", return_value=[]) as read:
            service.list_enrollments(self.lecturer, "PYTHON")
            read.assert_called_once_with("PYTHON", 2)

    def test_create_section(self):
        with patch.object(service.repo, "add_section", return_value=1) as add:
            service.add_section(self.admin, self.data)
            add.assert_called_once_with(("PYTHON02", "Lập trình Python - nhóm 02", 1, 1, 2))

    def test_create_unassigned_section(self):
        self.assertIsNone(service.validate_section(dict(self.data, lecturer_id=None))[-1])

    def test_invalid_section_code(self):
        with self.assertRaises(ValueError):
            service.validate_section(dict(self.data, section_code="A B"))

    def test_required_section_name(self):
        with self.assertRaises(ValueError):
            service.validate_section(dict(self.data, section_name=" "))

    def test_required_references(self):
        for key in ("subject_id", "semester_id"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                service.validate_section(dict(self.data, **{key: None}))

    def test_inactive_lecturer_not_assignable(self):
        with patch.object(service.repo, "get_lecturer", return_value={"is_active": False}):
            with self.assertRaises(ValueError):
                service.validate_section(self.data)

    def test_admin_not_assignable(self):
        with patch.object(service.repo, "get_lecturer", return_value=None):
            with self.assertRaises(ValueError):
                service.validate_section(dict(self.data, lecturer_id=1))

    def test_update_section(self):
        with patch.object(service.repo, "update_section", return_value=1) as update:
            service.update_section(self.admin, 3, dict(self.data, section_name="Python mới"))
            update.assert_called_once_with(3, ("PYTHON02", "Python mới", 1, 1, 2))

    def test_preserve_course_and_semester_when_enrolled(self):
        with patch.object(service.repo, "get_section", return_value=dict(self.data, enrollment_count=2)):
            for key in ("subject_id", "semester_id"):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    service.update_section(self.admin, 3, dict(self.data, **{key: 2}))

    def test_delete_empty_section(self):
        with patch.object(service.repo, "delete_section", return_value=1) as delete:
            service.delete_section(self.admin, 3)
            delete.assert_called_once_with(3)

    def test_delete_section_with_students_denied(self):
        with patch.object(service.repo, "get_section", return_value=dict(self.data, enrollment_count=1)):
            with self.assertRaises(ValueError):
                service.delete_section(self.admin, 3)

    def test_add_enrollment(self):
        with patch.object(service.repo, "add_enrollment", return_value=1) as add:
            service.add_enrollment(self.admin, self.reg)
            add.assert_called_once_with(6, 3)

    def test_inactive_student_denied(self):
        with patch.object(service.repo, "get_student", return_value={"is_active": False}):
            with self.assertRaises(ValueError):
                service.add_enrollment(self.admin, self.reg)

    def test_missing_section_denied(self):
        with patch.object(service.repo, "get_section", return_value=None):
            with self.assertRaises(ValueError):
                service.add_enrollment(self.admin, self.reg)

    def test_update_enrollment_without_grade(self):
        with patch.object(service.repo, "update_enrollment", return_value=1) as edit:
            service.update_enrollment(self.admin, 9, dict(self.reg, student_id=5))
            edit.assert_called_once_with(9, 5, 3)

    def test_update_and_delete_with_grade_denied(self):
        with patch.object(service.repo, "get_enrollment", return_value={"student_id": 6, "section_id": 3, "grade_id": 5}):
            with self.assertRaises(ValueError):
                service.update_enrollment(self.admin, 9, dict(self.reg, student_id=5))
            with self.assertRaises(ValueError):
                service.delete_enrollment(self.admin, 9)

    def test_delete_enrollment_without_grade(self):
        with patch.object(service.repo, "delete_enrollment", return_value=1) as delete:
            service.delete_enrollment(self.admin, 9)
            delete.assert_called_once_with(9)

    def test_lecturer_writes_denied(self):
        for fn,args in [
            (service.add_section, (self.lecturer,self.data)),
            (service.update_section, (self.lecturer,3,self.data)),
            (service.delete_section, (self.lecturer,3)),
            (service.add_enrollment, (self.lecturer,self.reg)),
            (service.update_enrollment, (self.lecturer,9,self.reg)),
            (service.delete_enrollment, (self.lecturer,9)),
        ]:
            with self.subTest(fn=fn.__name__), self.assertRaises(PermissionError):
                fn(*args)

    def test_locked_account_read_denied(self):
        with patch.object(service, "get_actor", return_value={"role_name": "LECTURER","is_active": False}):
            with self.assertRaises(PermissionError):
                service.list_enrollments(self.lecturer)


if __name__ == "__main__":
    unittest.main()
