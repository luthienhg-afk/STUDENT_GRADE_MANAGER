"""Test REST API thật qua Flask test client; MySQL được mock."""
from decimal import Decimal
from unittest import TestCase, mock
from threading import Thread
import bcrypt
from mysql.connector import Error
from werkzeug.serving import make_server
from api import api_server as server
from api import api_client
from services import academic_service as academic
from services import grade_service as grades

P = "/api/v1"
PASSWORD = "Test5678"
HASH = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()
ADMIN = {"user_id":1,"username":"admin","full_name":"Quản trị viên","role_name":"ADMIN",
         "is_active":True,"password_hash":HASH}
LECT = dict(ADMIN,user_id=2,username="lecturer",full_name="Giảng viên",role_name="LECTURER")
GRADE = {"attendance_score":8,"midterm_score":7,"final_score":9,"note":None}


class TestAPI(TestCase):
    def setUp(self):
        self.app=server.create_app()
        self.client=self.app.test_client()
        self.rows={1:dict(ADMIN),2:dict(LECT)}
        def account(username=None,user_id=None):
            if user_id is not None:
                return self.rows.get(user_id)
            return next((row for row in self.rows.values() if row["username"]==username),None)
        self.account=mock.patch.object(server,"_account",side_effect=account)
        self.account.start()
        self.addCleanup(self.account.stop)
        self.actor=mock.patch.object(academic,"get_actor",side_effect=lambda user_id:self.rows.get(user_id))
        self.actor.start()
        self.addCleanup(self.actor.stop)
        # Actual bcrypt verification; no real password or DB used.
        self.verify=mock.patch.object(server,"verify_password",side_effect=lambda text, hashed:bcrypt.checkpw(text.encode(),hashed.encode()))
        self.verify.start()
        self.addCleanup(self.verify.stop)

    def auth(self,username="admin"):
        response=self.client.post(P+"/auth/login",json={"username":username,"password":PASSWORD})
        self.assertEqual(response.status_code,200)
        data=response.json["data"]
        self.assertNotIn("password_hash",data["user"])
        return {"Authorization":"Bearer "+data["access_token"]}

    def test_health(self):
        with mock.patch.object(server,"fetch_one",return_value={"ok":1}):
            r=self.client.get(P+"/health")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json["data"]["database"],"connected")
        self.assertEqual(r.headers["Cache-Control"],"no-store")

    def test_health_db_error(self):
        with mock.patch.object(server,"fetch_one",side_effect=Error("secret connection details")):
            r=self.client.get(P+"/health")
        self.assertEqual(r.status_code,503)
        self.assertNotIn("secret",r.get_data(as_text=True))

    def test_protected(self):
        for path in ("students","sections","enrollments","reports","auth/me","sections/3/grades"):
            self.assertEqual(self.client.get(P+"/"+path).status_code,401)

    def test_login_and_me(self):
        r=self.client.get(P+"/auth/me",headers=self.auth())
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json["data"],{"user_id":1,"username":"admin","full_name":"Quản trị viên","role_name":"ADMIN"})

    def test_wrong_password(self):
        r=self.client.post(P+"/auth/login",json={"username":"admin","password":"wrong"})
        self.assertEqual(r.status_code,401)

    def test_locked_login(self):
        self.rows[1]["is_active"]=False
        self.assertEqual(self.client.post(P+"/auth/login",json={"username":"admin","password":PASSWORD}).status_code,401)

    def test_body_validation(self):
        for data in ([],None,{"password":5},{"username":"admin","password":"a"*73}):
            self.assertEqual(self.client.post(P+"/auth/login",json=data).status_code,400)

    def test_logout_revokes(self):
        headers=self.auth()
        self.assertEqual(self.client.post(P+"/auth/logout",headers=headers).status_code,200)
        self.assertEqual(self.client.get(P+"/auth/me",headers=headers).status_code,401)

    def test_expired(self):
        with mock.patch.object(server,"monotonic",return_value=10):
            headers=self.auth()
        with mock.patch.object(server,"monotonic",return_value=1811):
            self.assertEqual(self.client.get(P+"/auth/me",headers=headers).status_code,401)

    def test_lock_revokes(self):
        headers=self.auth()
        self.rows[1]["is_active"]=False
        self.assertEqual(self.client.get(P+"/auth/me",headers=headers).status_code,401)

    def test_password_change_revokes(self):
        headers=self.auth()
        self.rows[1]["password_hash"]="changed"
        self.assertEqual(self.client.get(P+"/auth/me",headers=headers).status_code,401)

    def test_role_change_revokes(self):
        headers=self.auth()
        self.rows[1]["role_name"]="LECTURER"
        self.assertEqual(self.client.get(P+"/auth/me",headers=headers).status_code,401)

    def test_rate_limit(self):
        for _ in range(10):
            self.assertEqual(self.client.post(P+"/auth/login",json={"username":"admin","password":"bad"}).status_code,401)
        self.assertEqual(self.client.post(P+"/auth/login",json={"username":"admin","password":PASSWORD}).status_code,429)

    def test_admin_students(self):
        with mock.patch.object(server,"fetch_all",return_value=[{"student_code":"SV001"}]) as read:
            r=self.client.get(P+"/students?keyword=SV001",headers=self.auth())
        self.assertEqual(r.status_code,200)
        self.assertEqual(read.call_args.args[1],("%SV001%",)*3)

    def test_lecturer_students_denied(self):
        with mock.patch.object(server,"fetch_all") as read:
            self.assertEqual(self.client.get(P+"/students",headers=self.auth("lecturer")).status_code,403)
        read.assert_not_called()

    def test_sections_scoped(self):
        with mock.patch.object(academic.repo,"list_sections",return_value=[]) as read:
            r=self.client.get(P+"/sections?keyword=Python",headers=self.auth("lecturer"))
        self.assertEqual(r.status_code,200)
        read.assert_called_once_with("Python",2)

    def test_enrollments_scoped(self):
        with mock.patch.object(academic.repo,"list_enrollments",return_value=[]) as read:
            r=self.client.get(P+"/enrollments",headers=self.auth("lecturer"))
        self.assertEqual(r.status_code,200)
        read.assert_called_once_with("",2)

    def test_grade_other_lecturer_denied(self):
        with mock.patch.object(grades.repo,"get_section_scope",return_value={"lecturer_id":3}),mock.patch.object(grades.repo,"list_grade_rows") as read:
            r=self.client.get(P+"/sections/3/grades",headers=self.auth("lecturer"))
        self.assertEqual(r.status_code,403)
        read.assert_not_called()

    def test_grade_scoped_and_decimal(self):
        row={"grade_id":1,"total_score":Decimal("8.50")}
        with mock.patch.object(grades.repo,"get_section_scope",return_value={"lecturer_id":2}),mock.patch.object(grades.repo,"list_grade_rows",return_value=[row]) as read:
            r=self.client.get(P+"/sections/3/grades",headers=self.auth("lecturer"))
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json["data"][0]["total_score"],"8.50")
        self.assertEqual(r.json["data"][0]["grade_letter"],"A")
        read.assert_called_once_with(3,"",2)

    def test_put_grade(self):
        with mock.patch.object(grades.repo,"save_grade",return_value=1) as save:
            r=self.client.put(P+"/grades/7",headers=self.auth("lecturer"),json=GRADE)
        self.assertEqual(r.status_code,200)
        save.assert_called_once_with(2,"LECTURER",7,(Decimal("8.00"),Decimal("7.00"),Decimal("9.00"),None))

    def test_put_grade_invalid(self):
        with mock.patch.object(grades.repo,"save_grade") as save:
            headers=self.auth()
            for data in ({},dict(GRADE,final_score=11),dict(GRADE,note=[]),dict(GRADE,midterm_score=True)):
                self.assertEqual(self.client.put(P+"/grades/7",headers=headers,json=data).status_code,400)
        save.assert_not_called()

    def test_put_grade_denied(self):
        with mock.patch.object(grades.repo,"save_grade",side_effect=PermissionError("Không có quyền.")):
            r=self.client.put(P+"/grades/7",headers=self.auth("lecturer"),json=GRADE)
        self.assertEqual(r.status_code,403)

    def test_delete_grade_admin_only(self):
        with mock.patch.object(grades.repo,"delete_grade",return_value=1) as delete:
            self.assertEqual(self.client.delete(P+"/grades/7",headers=self.auth("lecturer")).status_code,403)
            self.assertEqual(self.client.delete(P+"/grades/7",headers=self.auth()).status_code,200)
        delete.assert_called_once_with(1,"ADMIN",7)

    def test_report_filters(self):
        with mock.patch.object(server.reports,"build_report",return_value={"rows":[],"stats":{"passed":0}}) as report:
            r=self.client.get(P+"/reports?section_id=3&keyword=SV001",headers=self.auth("lecturer"))
        self.assertEqual(r.status_code,200)
        report.assert_called_once_with({"user_id":2,"username":"lecturer","full_name":"Giảng viên","role_name":"LECTURER"},semester_id=None,subject_id=None,section_id=3,keyword="SV001")

    def test_report_invalid_filter(self):
        with mock.patch.object(server.reports,"build_report") as report:
            r=self.client.get(P+"/reports?section_id=abc",headers=self.auth())
        self.assertEqual(r.status_code,400)
        report.assert_not_called()

    def test_http_client_integration(self):
        # Real HTTP via a local server with a free port. No MySQL writes.
        httpd=make_server("127.0.0.1",0,self.app)
        thread=Thread(target=httpd.serve_forever,daemon=True)
        thread.start()
        client=api_client.ApiClient()
        try:
            with mock.patch.object(api_client,"BASE_URL",f"http://127.0.0.1:{httpd.server_port}/api/v1"),mock.patch.object(server,"fetch_one",return_value={"ok":1}),mock.patch.object(academic.repo,"list_sections",return_value=[{"section_id":3}]):
                self.assertEqual(client.health()["database"],"connected")
                self.assertEqual(client.login("lecturer",PASSWORD)["role_name"],"LECTURER")
                self.assertEqual(client.sections(),[{"section_id":3}])
                client.logout()
                self.assertIsNone(client.token)
                with self.assertRaises(api_client.ApiError):
                    client.sections()
        finally:
            client.close()
            httpd.shutdown()
            thread.join(timeout=2)
            httpd.server_close()
