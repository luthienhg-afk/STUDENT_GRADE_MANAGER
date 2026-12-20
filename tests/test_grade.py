"""Unit tests nhap diem. Database duoc mock, khong ghi MySQL that."""
import unittest
from decimal import Decimal
from unittest.mock import patch, MagicMock
from services import grade_service as service
from repositories import grade_repository as repo


class TestGrade(unittest.TestCase):
    def setUp(self):
        self.admin = {"user_id": 1, "role_name": "ADMIN"}
        self.lecturer = {"user_id": 2, "role_name": "LECTURER"}
        self.data = {"attendance_score":"8", "midterm_score":"7", "final_score":"9", "note":""}

    def test_zero_is_valid(self):
        self.assertEqual(service.parse_score("0"), Decimal("0.00"))
        self.assertEqual(service.calculate_total("0", "0", "0"), Decimal("0.00"))

    def test_ten_is_valid(self):
        self.assertEqual(service.parse_score("10"), Decimal("10.00"))
        self.assertEqual(service.calculate_total("10", "10", "10"), Decimal("10.00"))

    def test_decimal_comma(self):
        self.assertEqual(service.parse_score("8,25"), Decimal("8.25"))

    def test_blank_is_null(self):
        self.assertIsNone(service.parse_score(""))
        self.assertIsNone(service.parse_score(None))
        self.assertIsNone(service.calculate_total("8", "", "9"))

    def test_invalid_scores(self):
        for value in ("-1", "10.01", "11", "abc", "5.123", "NaN", "1e1", "8,5.0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                service.parse_score(value)

    def test_weighted_total(self):
        self.assertEqual(service.calculate_total("8","7","9"), Decimal("8.30"))
        self.assertEqual(service.calculate_total("6","5","3"), Decimal("3.90"))

    def test_round_half_up(self):
        self.assertEqual(service.calculate_total("0.05","0","0"), Decimal("0.01"))
        self.assertEqual(service.calculate_total("0.04","0","0"), Decimal("0.00"))

    def test_letter_boundaries(self):
        for total, expected in [("3.99",("F","Không đạt")),("4.00",("D","Đạt")),("5.49",("D","Đạt")),
                                ("5.50",("C","Đạt")),("6.99",("C","Đạt")),("7",("B","Đạt")),
                                ("8.49",("B","Đạt")),("8.50",("A","Đạt")),("10",("A","Đạt"))]:
            with self.subTest(total=total):
                self.assertEqual(service.classify(Decimal(total)),expected)

    def test_unfinished_classification(self):
        self.assertEqual(service.classify(None),("—","Chưa đủ điểm"))

    def test_partial_grade(self):
        values = service.validate_grade(dict(self.data, final_score=""))
        self.assertEqual(values, (Decimal("8.00"),Decimal("7.00"),None,None))

    def test_all_blank_denied(self):
        with self.assertRaises(ValueError):
            service.validate_grade({"attendance_score":"","midterm_score":"","final_score":"","note":""})

    def test_note_only(self):
        self.assertEqual(service.validate_grade({"note":"Vắng thi"}), (None,None,None,"Vắng thi"))

    def test_note_length(self):
        with self.assertRaises(ValueError):
            service.validate_grade(dict(self.data,note="x"*256))

    def test_admin_read(self):
        with patch.object(service,"require_user",return_value="ADMIN"), patch.object(repo,"get_section_scope",return_value={"lecturer_id":None}), patch.object(repo,"list_grade_rows",return_value=[]) as read:
            service.list_grades(self.admin,3,"SV006")
            read.assert_called_once_with(3,"SV006",None)

    def test_lecturer_read_assigned(self):
        with patch.object(service,"require_user",return_value="LECTURER"), patch.object(repo,"get_section_scope",return_value={"lecturer_id":2}), patch.object(repo,"list_grade_rows",return_value=[]) as read:
            service.list_grades(self.lecturer,3,"")
            read.assert_called_once_with(3,"",2)

    def test_lecturer_read_other_denied(self):
        with patch.object(service,"require_user",return_value="LECTURER"), patch.object(repo,"get_section_scope",return_value={"lecturer_id":3}), patch.object(repo,"list_grade_rows") as read:
            with self.assertRaises(PermissionError):
                service.list_grades(self.lecturer,3)
            read.assert_not_called()

    def test_save_valid(self):
        with patch.object(service,"require_user",return_value="LECTURER"), patch.object(repo,"save_grade",return_value=1) as save:
            service.save_grade(self.lecturer,7,self.data)
            save.assert_called_once_with(2,"LECTURER",7,(Decimal("8.00"),Decimal("7.00"),Decimal("9.00"),None))

    def test_save_invalid_no_write(self):
        with patch.object(service,"require_user",return_value="ADMIN"), patch.object(repo,"save_grade") as save:
            with self.assertRaises(ValueError):
                service.save_grade(self.admin,7,dict(self.data,final_score="11"))
            save.assert_not_called()

    def test_delete_admin_only(self):
        with patch.object(service,"require_user",side_effect=PermissionError), patch.object(repo,"delete_grade") as delete:
            with self.assertRaises(PermissionError):
                service.delete_grade(self.lecturer,7)
            delete.assert_not_called()

    def test_delete_admin(self):
        with patch.object(service,"require_user",return_value="ADMIN") as auth, patch.object(repo,"delete_grade",return_value=1) as delete:
            service.delete_grade(self.admin,7)
            auth.assert_called_once_with(self.admin,admin_only=True)
            delete.assert_called_once_with(1,"ADMIN",7)


class TestGradeTransaction(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()
        self.cursor = self.db.cursor.return_value
        self.cursor.rowcount = 1
        conn = patch.object(repo,"get_connection",return_value=self.db)
        conn.start()
        self.addCleanup(conn.stop)
        self.values = (Decimal("8"),Decimal("7"),Decimal("9"),None)

    def test_save_transaction(self):
        self.cursor.fetchone.side_effect = [{"is_active":True,"role_name":"LECTURER"},{"lecturer_id":2}]
        repo.save_grade(2,"LECTURER",7,self.values)
        statement,params = self.cursor.execute.call_args.args
        self.assertIn("INSERT INTO grades",statement)
        self.assertNotIn("total_score",statement)
        self.assertEqual(statement.count("%s"),len(params))
        self.assertEqual(params[0],7)
        self.db.commit.assert_called_once()
        self.db.rollback.assert_not_called()
        self.db.close.assert_called_once()

    def test_unassigned_write_rollback(self):
        self.cursor.fetchone.side_effect = [{"is_active":True,"role_name":"LECTURER"},{"lecturer_id":3}]
        with self.assertRaises(PermissionError):
            repo.save_grade(2,"LECTURER",7,self.values)
        self.assertEqual(self.cursor.execute.call_count,2)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()

    def test_locked_user_rollback(self):
        self.cursor.fetchone.return_value = {"is_active":False,"role_name":"LECTURER"}
        with self.assertRaises(PermissionError):
            repo.save_grade(2,"LECTURER",7,self.values)
        self.db.rollback.assert_called_once()

    def test_missing_enrollment_rollback(self):
        self.cursor.fetchone.side_effect = [{"is_active":True,"role_name":"ADMIN"},None]
        with self.assertRaises(ValueError):
            repo.save_grade(1,"ADMIN",7,self.values)
        self.db.rollback.assert_called_once()

    def test_lecturer_delete_denied_in_repository(self):
        self.cursor.fetchone.return_value = {"is_active":True,"role_name":"LECTURER"}
        with self.assertRaises(PermissionError):
            repo.delete_grade(2,"LECTURER",7)
        self.db.rollback.assert_called_once()

    def test_admin_delete_preserves_enrollment(self):
        self.cursor.fetchone.side_effect = [{"is_active":True,"role_name":"ADMIN"},{"lecturer_id":None}]
        repo.delete_grade(1,"ADMIN",7)
        statement,params = self.cursor.execute.call_args.args
        self.assertIn("DELETE FROM grades",statement)
        self.assertEqual(params,(7,))
        self.db.commit.assert_called_once()

    def test_database_failure_rollback(self):
        self.cursor.fetchone.side_effect = [{"is_active":True,"role_name":"ADMIN"},{"lecturer_id":None}]
        self.cursor.execute.side_effect = [None,None,RuntimeError("database failure")]
        with self.assertRaises(RuntimeError):
            repo.save_grade(1,"ADMIN",7,self.values)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
