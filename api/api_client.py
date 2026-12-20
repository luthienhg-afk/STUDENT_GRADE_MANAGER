"""HTTP client giới hạn kết nối loopback tới API của ứng dụng."""
import requests

BASE_URL = "http://127.0.0.1:5050/api/v1"


class ApiError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class ApiClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.trust_env = False
        self.token = None

    def request(self, method, endpoint, *, data=None, params=None, authenticated=True):
        if not endpoint.startswith("/") or endpoint.startswith("//") or "://" in endpoint:
            raise ValueError("Endpoint không hợp lệ.")
        headers = {}
        if authenticated:
            if not self.token:
                raise ApiError("Vui lòng đăng nhập API.", 401)
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            response = self.session.request(method, BASE_URL + endpoint, json=data,
                params=params, headers=headers, timeout=(2, 6), allow_redirects=False)
        except requests.RequestException as exc:
            raise ApiError("Không thể kết nối API. Hãy chạy máy chủ Flask ở cổng 5050.") from exc
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError("Máy chủ trả về dữ liệu không hợp lệ.", response.status_code) from exc
        if response.status_code == 401 and authenticated:
            self.token = None
        if (not isinstance(payload, dict) or not response.ok or payload.get("ok") is not True
                or "data" not in payload):
            message = payload.get("error", "Yêu cầu thất bại.") if isinstance(payload, dict) else "Yêu cầu thất bại."
            raise ApiError(str(message), response.status_code)
        return payload["data"]

    def health(self):
        return self.request("GET", "/health", authenticated=False)

    def login(self, username, password):
        self.token = None
        result = self.request("POST", "/auth/login",
                              data={"username": username, "password": password}, authenticated=False)
        self.token = result["access_token"]
        return result["user"]

    def logout(self):
        try:
            if self.token:
                self.request("POST", "/auth/logout")
        finally:
            self.token = None

    def close(self):
        self.token = None
        self.session.close()

    def students(self, keyword=""):
        return self.request("GET", "/students", params={"keyword": keyword})

    def sections(self, keyword=""):
        return self.request("GET", "/sections", params={"keyword": keyword})

    def enrollments(self, keyword=""):
        return self.request("GET", "/enrollments", params={"keyword": keyword})

    def grades(self, section_id, keyword=""):
        return self.request("GET", f"/sections/{int(section_id)}/grades", params={"keyword": keyword})

    def report(self, **filters):
        return self.request("GET", "/reports", params={key: value for key, value in filters.items() if value is not None})

    def save_grade(self, enrollment_id, data):
        return self.request("PUT", f"/grades/{int(enrollment_id)}", data=data)

    def delete_grade(self, enrollment_id):
        return self.request("DELETE", f"/grades/{int(enrollment_id)}")
