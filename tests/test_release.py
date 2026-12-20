"""Unit tests cho công cụ phát hành; không đọc MySQL thật."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import contextlib
import io
import os
import sys

import finalize_project as release
import sgm_release


class TestRelease(TestCase):
    def test_env_template_does_not_copy_credentials(self):
        with TemporaryDirectory() as temp:
            src=Path(temp)/".env"
            src.write_text("DB_HOST=local\nDB_PORT=1234\nDB_USER=private_user\nDB_PASSWORD=secret-test\nDB_NAME=old\nEXTRA_TOKEN=abc-secret\n")
            target=Path(temp)/"output"
            release.make_env_example(src,target,"demo_db")
            content=target.read_text()
            self.assertIn('DB_NAME="demo_db"',content)
            self.assertIn("DB_PASSWORD=\n",content)
            for secret in ("private_user","secret-test","abc-secret","1234"):
                self.assertNotIn(secret,content)

    def test_existing_local_config_preserved(self):
        with TemporaryDirectory() as temp:
            src=Path(temp)/"source"
            src.write_text("DB_PASSWORD=new")
            folder=Path(temp)/"local"
            folder.mkdir()
            old=folder/".env"
            old.write_text("DB_PASSWORD=old")
            with mock.patch.object(sgm_release,"data_directory",return_value=folder), contextlib.redirect_stdout(io.StringIO()):
                release.copy_local_config(src)
            self.assertEqual(old.read_text(),"DB_PASSWORD=old")

    def test_hardcoded_password_detection(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"settings.py"
            p.write_text('DB_PASSWORD = "demo123"\n')
            self.assertEqual(release.suspicious_password(p),[1])
            p.write_text('import os\nDB_PASSWORD = os.getenv("DB_PASSWORD", "")\n')
            self.assertEqual(release.suspicious_password(p),[])
            p.write_text('import os\nDB_PASSWORD = os.getenv("DB_PASSWORD", "demo123")\n')
            self.assertEqual(release.suspicious_password(p),[2])

    def test_stop_api_owned_server(self):
        server=mock.Mock()
        thread=mock.Mock()
        sgm_release.stop_api((server,thread))
        server.shutdown.assert_called_once_with()
        thread.join.assert_called_once_with(timeout=3)
        server.server_close.assert_called_once_with()

    def test_stop_api_skips_external_server(self):
        sgm_release.stop_api(None)

    def test_non_windows_build_denied(self):
        with mock.patch.object(release.os,"name","posix"):
            with self.assertRaisesRegex(RuntimeError,"Windows"):
                release.build()
