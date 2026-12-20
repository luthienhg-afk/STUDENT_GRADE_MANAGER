"""Unit tests quan ly tai khoan - khong ghi MySQL."""
import unittest
from unittest.mock import patch
from services import account_service as service


class TestAccounts(unittest.TestCase):
    def setUp(self):
        self.admin = {"user_id": 1, "role_name": "ADMIN"}
        self.lecturer = {"user_id": 2, "role_name": "LECTURER"}
        self.data = {"username": "gv_test", "full_name": "Giảng viên thử nghiệm",
                     "email": "gv_test@example.com", "role_name": "LECTURER",
                     "password": "Abcd12", "confirm": "Abcd12"}
        actor = patch.object(service.repo, "get_actor", return_value={"role_name": "ADMIN", "is_active": True})
        actor.start()
        self.addCleanup(actor.stop)
        target = patch.object(service.repo, "get_target", return_value={"user_id": 2, "username": "gv_test", "role_name": "LECTURER"})
        target.start()
        self.addCleanup(target.stop)

    def test_admin_list(self):
        with patch.object(service.repo, "list_accounts", return_value=[]) as read:
            self.assertEqual(service.list_accounts(self.admin, "gv"), [])
            read.assert_called_once_with("gv")

    def test_create_lecturer_six_chars_hash_only(self):
        with patch.object(service, "hash_password", return_value="hashed") as h, patch.object(service.repo, "create_account", return_value=1) as add:
            service.create_account(self.admin, self.data)
            h.assert_called_once_with("Abcd12")
            add.assert_called_once_with(1, "gv_test", "Giảng viên thử nghiệm", "gv_test@example.com", "hashed", "LECTURER")

    def test_create_admin(self):
        with patch.object(service, "hash_password", return_value="hashed"), patch.object(service.repo, "create_account", return_value=1) as add:
            service.create_account(self.admin, dict(self.data, role_name="ADMIN"))
            self.assertEqual(add.call_args.args[-1], "ADMIN")

    def test_role_required_and_valid(self):
        for value in ("", None, "STUDENT", "UNKNOWN"):
            with self.subTest(role=value), self.assertRaises(ValueError):
                service.create_account(self.admin, dict(self.data, role_name=value))

    def test_invalid_username(self):
        with self.assertRaises(ValueError):
            service.create_account(self.admin, dict(self.data, username="a b"))

    def test_invalid_profile(self):
        for data in [dict(self.data, full_name=""), dict(self.data, full_name="123"), dict(self.data, email="bad")]:
            with self.assertRaises(ValueError):
                service.create_account(self.admin, data)

    def test_five_chars_rejected(self):
        with self.assertRaises(ValueError):
            service.create_account(self.admin, dict(self.data, password="short", confirm="short"))

    def test_long_password_bytes(self):
        with self.assertRaises(ValueError):
            service.create_account(self.admin, dict(self.data, password="á"*37, confirm="á"*37))

    def test_mismatch_password(self):
        with self.assertRaises(ValueError):
            service.create_account(self.admin, dict(self.data, confirm="abcd13"))

    def test_whitespace_password(self):
        with self.assertRaises(ValueError):
            service.validate_password("      ", "      ")

    def test_edit(self):
        with patch.object(service.repo, "update_account", return_value=1) as update:
            service.update_account(self.admin, 2, dict(self.data, email=""))
            update.assert_called_once_with(1, 2, "Giảng viên thử nghiệm", None)

    def test_lock_unlock(self):
        with patch.object(service.repo, "set_active", return_value=1) as update:
            service.set_active(self.admin, 2, False)
            service.set_active(self.admin, 2, True)
            self.assertEqual([call.args for call in update.call_args_list], [(1, 2, False), (1, 2, True)])

    def test_delete(self):
        with patch.object(service.repo, "delete_account", return_value=1) as delete:
            service.delete_account(self.admin, 2)
            delete.assert_called_once_with(1, 2)

    def test_other_admin_manageable(self):
        with patch.object(service.repo, "get_target", return_value={"user_id": 3, "username": "admin_test", "role_name": "ADMIN"}), patch.object(service.repo, "set_active", return_value=1) as update:
            service.set_active(self.admin, 3, False)
            update.assert_called_once_with(1, 3, False)

    def test_self_protected(self):
        with self.assertRaises(PermissionError):
            service.set_active(self.admin, 1, False)

    def test_bootstrap_admin_protected(self):
        with patch.object(service.repo, "get_target", return_value={"user_id": 3, "username": "admin", "role_name": "ADMIN"}):
            with self.assertRaises(PermissionError):
                service.delete_account(self.admin, 3)

    def test_lecturer_denied(self):
        for fn, args in [(service.list_accounts, (self.lecturer,)),
                         (service.create_account, (self.lecturer, self.data)),
                         (service.update_account, (self.lecturer, 3, self.data)),
                         (service.set_active, (self.lecturer, 3, False)),
                         (service.delete_account, (self.lecturer, 3))]:
            with self.assertRaises(PermissionError):
                fn(*args)

    def test_db_role_checked(self):
        with patch.object(service.repo, "get_actor", return_value={"role_name": "LECTURER", "is_active": True}):
            with self.assertRaises(PermissionError):
                service.list_accounts(self.admin)

    def test_locked_admin_denied(self):
        with patch.object(service.repo, "get_actor", return_value={"role_name": "ADMIN", "is_active": False}):
            with self.assertRaises(PermissionError):
                service.list_accounts(self.admin)


if __name__ == "__main__":
    unittest.main()
