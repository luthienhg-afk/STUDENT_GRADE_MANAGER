"""REST API local cho Student Grade Manager; không thay đổi schema."""
from datetime import date, datetime
from decimal import Decimal
from functools import wraps
import hashlib
import re
import secrets
from threading import Lock
from time import monotonic

from flask import Flask, g, jsonify, request
from flask.json.provider import DefaultJSONProvider
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from config.database import fetch_one, fetch_all
from utils.security import verify_password
from services import academic_service as academic
from services import grade_service as grades
from services import report_service as reports

PREFIX = "/api/v1"
TOKEN_TTL = 1800
MAX_SESSIONS = 256


class JSONProvider(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value, Decimal):
            return str(value)  # giữ chính xác số thập phân
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return DefaultJSONProvider.default(value)


def _digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _credential_hash(row):
    value = row["password_hash"]
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode("utf-8")).digest()


def _profile(row):
    return {name: row[name] for name in ("user_id", "username", "full_name", "role_name")}


def _account(username=None, user_id=None):
    where = "u.username = %s" if username is not None else "u.user_id = %s"
    return fetch_one("""
        SELECT u.user_id, u.username, u.full_name, u.password_hash, u.is_active, r.role_name
        FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE """ + where + " LIMIT 1", (username if username is not None else user_id,))


def _eligible(row):
    return bool(row and row["is_active"] and row["role_name"] in ("ADMIN", "LECTURER"))


def create_app():
    app = Flask(__name__)
    app.json = JSONProvider(app)
    app.json.ensure_ascii = False
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]
    sessions = {}
    session_lock = Lock()
    failures = []  # single loopback server, cap login attempts across all accounts

    def fail(message, status):
        return jsonify(ok=False, error=message), status

    def success(data, status=200):
        return jsonify(ok=True, data=data), status

    def body():
        value = request.get_json(silent=True)
        if not isinstance(value, dict):
            raise ValueError("Yêu cầu JSON là một object.")
        return value

    def keyword():
        value = request.args.get("keyword", "").strip()
        if len(value) > 200:
            raise ValueError("Từ khóa tối đa 200 ký tự.")
        return value

    def optional_id(name):
        value = request.args.get(name)
        if value is None or value == "":
            return None
        if not re.fullmatch(r"[0-9]{1,10}", value) or int(value) < 1:
            raise ValueError(f"{name} không hợp lệ.")
        return int(value)

    def token_key():
        auth = request.headers.get("Authorization", "")
        match = re.fullmatch(r"Bearer ([A-Za-z0-9_-]{40,64})", auth)
        return _digest(match.group(1)) if match else None

    def auth_required(admin_only=False):
        def decorator(fn):
            @wraps(fn)
            def wrapper(*args, **kwargs):
                key = token_key()
                now = monotonic()
                with session_lock:
                    record = sessions.get(key)
                    if record and record["until"] <= now:
                        sessions.pop(key, None)
                        record = None
                if not record:
                    return fail("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.", 401)
                row = _account(user_id=record["user_id"])
                if (not _eligible(row) or row["role_name"] != record["role_name"]
                        or _credential_hash(row) != record["credential"]):
                    with session_lock:
                        sessions.pop(key, None)
                    return fail("Tài khoản đã thay đổi. Vui lòng đăng nhập lại.", 401)
                g.user = _profile(row)
                g.token_key = key
                if admin_only and g.user["role_name"] != "ADMIN":
                    return fail("Chỉ quản trị viên được truy cập.", 403)
                return fn(*args, **kwargs)
            return wrapper
        return decorator

    @app.after_request
    def protect_response(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(ValueError)
    def validation_error(exc):
        return fail(str(exc), 400)

    @app.errorhandler(PermissionError)
    def denied(exc):
        return fail(str(exc), 403)

    @app.errorhandler(Error)
    def database_error(exc):
        if exc.errno in (1062, 1451, 1452):
            return fail("Dữ liệu trùng hoặc có ràng buộc liên quan.", 409)
        return fail("Không thể xử lý yêu cầu với MySQL.", 503)

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return fail("Yêu cầu API không hợp lệ.", exc.code or 500)

    @app.errorhandler(Exception)
    def unexpected_error(exc):
        # Không đưa traceback, SQL, cấu hình hay thông tin nhạy cảm ra client.
        app.logger.error("Lỗi API: %s", type(exc).__name__)
        return fail("Lỗi máy chủ.", 500)

    @app.get(PREFIX + "/health")
    def health():
        result = fetch_one("SELECT 1 AS ok")
        if not result or result.get("ok") != 1:
            return fail("MySQL không sẵn sàng.", 503)
        return success({"service": "Student Grade Manager", "database": "connected", "version": "v1"})

    @app.post(PREFIX + "/auth/login")
    def login():
        data = body()
        username, password = data.get("username"), data.get("password")
        if (not isinstance(username, str) or not username.strip() or len(username) > 100
                or not isinstance(password, str) or not password or len(password.encode("utf-8")) > 72):
            return fail("Tên đăng nhập hoặc mật khẩu không hợp lệ.", 400)
        now = monotonic()
        with session_lock:
            failures[:] = [t for t in failures if now - t < 60]
            if len(failures) >= 10:
                return fail("Quá nhiều lần thử. Vui lòng thử lại sau một phút.", 429)
            # giữ chỗ trước kiểm tra để giới hạn cả các yêu cầu đồng thời
            failures.append(now)
        row = _account(username=username.strip())
        valid = _eligible(row) and verify_password(password, row["password_hash"])
        if not valid:
            return fail("Tên đăng nhập hoặc mật khẩu không chính xác.", 401)
        token = secrets.token_urlsafe(32)
        with session_lock:
            if now in failures:
                failures.remove(now)
            for key in list(sessions):
                if sessions[key]["until"] <= monotonic():
                    del sessions[key]
            if len(sessions) >= MAX_SESSIONS:
                return fail("Máy chủ có quá nhiều phiên. Vui lòng thử lại sau.", 503)
            sessions[_digest(token)] = {"user_id": row["user_id"], "role_name": row["role_name"],
                "credential": _credential_hash(row), "until": monotonic() + TOKEN_TTL}
        return success({"access_token": token, "token_type": "Bearer",
                        "expires_in": TOKEN_TTL, "user": _profile(row)})

    @app.post(PREFIX + "/auth/logout")
    @auth_required()
    def logout():
        with session_lock:
            sessions.pop(g.token_key, None)
        return success({"message": "Đã đăng xuất."})

    @app.get(PREFIX + "/auth/me")
    @auth_required()
    def me():
        return success(g.user)

    @app.get(PREFIX + "/students")
    @auth_required(admin_only=True)
    def students():
        academic.require_user(g.user, admin_only=True)
        pattern = f"%{keyword()}%"
        rows = fetch_all("""
            SELECT s.student_id, s.student_code, s.full_name, c.class_code, s.is_active
            FROM students s JOIN classes c ON s.class_id = c.class_id
            WHERE s.student_code LIKE %s OR s.full_name LIKE %s OR c.class_code LIKE %s
            ORDER BY s.student_code
        """, (pattern, pattern, pattern))
        return success(rows)

    @app.get(PREFIX + "/sections")
    @auth_required()
    def sections():
        return success(academic.list_sections(g.user, keyword()))

    @app.get(PREFIX + "/enrollments")
    @auth_required()
    def enrollments():
        return success(academic.list_enrollments(g.user, keyword()))

    @app.get(PREFIX + "/sections/<int:section_id>/grades")
    @auth_required()
    def list_grades(section_id):
        rows = []
        for record in grades.list_grades(g.user, section_id, keyword()):
            row = dict(record)
            row["grade_letter"], row["result"] = grades.classify(row["total_score"])
            if row["grade_id"] is None:
                row["result"] = "Chưa nhập"
            rows.append(row)
        return success(rows)

    @app.put(PREFIX + "/grades/<int:enrollment_id>")
    @auth_required()
    def save_grade(enrollment_id):
        data = body()
        fields = (*grades.SCORE_FIELDS, "note")
        if set(data) != set(fields):
            raise ValueError("PUT cần đủ attendance_score, midterm_score, final_score, note; dùng null cho điểm chưa nhập.")
        for name in grades.SCORE_FIELDS:
            value = data[name]
            if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int, float))):
                raise ValueError("Điểm phải là số hoặc null.")
        if data["note"] is not None and not isinstance(data["note"], str):
            raise ValueError("Ghi chú phải là chuỗi hoặc null.")
        grades.save_grade(g.user, enrollment_id, data)
        return success({"message": "Đã lưu điểm.", "enrollment_id": enrollment_id})

    @app.delete(PREFIX + "/grades/<int:enrollment_id>")
    @auth_required(admin_only=True)
    def delete_grade(enrollment_id):
        grades.delete_grade(g.user, enrollment_id)
        return success({"message": "Đã xóa điểm.", "enrollment_id": enrollment_id})

    @app.get(PREFIX + "/reports")
    @auth_required()
    def report():
        return success(reports.build_report(g.user,
                                            semester_id=optional_id("semester_id"),
                                            subject_id=optional_id("subject_id"),
                                            section_id=optional_id("section_id"),
                                            keyword=keyword()))

    return app


if __name__ == "__main__":
    # Local development server only. Run: python -m api.api_server
    create_app().run(host="127.0.0.1", port=5050, debug=False, use_reloader=False)
