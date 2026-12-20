# Student Grade Manager — Hoàn thiện Đề tài 6

## 1. Kiểm tra và build trên Windows
Giải nén gói này vào dự án đã hoàn thành. Không cần sửa SQL hay cài lại môi trường.
Tắt ứng dụng và Ctrl+C terminal đang chạy Flask. Mở PowerShell tại thư mục dự án.

```powershell
.\.venv\Scripts\Activate.ps1
python finalize_project.py check
```

Lệnh kiểm tra cú pháp, thư viện, 9 bảng/cột chính, cột tổng điểm GENERATED, health API và toàn bộ unittest. MySQL chỉ được đọc khi kiểm tra schema/health. Log unittest nằm trong release_output/verification. Bộ test dự kiến 128 bài nếu giữ nguyên 122 bài đã có và 6 bài phát hành; có thể khác nếu bạn có thêm test. Không tiếp tục build nếu lỗi.

```powershell
python finalize_project.py build --copy-config
```

PyInstaller đã có trong danh sách thư viện cài trước đó; nếu thiếu: python -m pip install pyinstaller.
Build kiểm tra lại trước khi tạo app. Thư mục portable: release_output/dist/StudentGradeManager.
Chạy StudentGradeManager.exe bên trong thư mục (không di chuyển một mình file exe).
Tùy chọn --copy-config sao chép .env hiện có vào %LOCALAPPDATA%\StudentGradeManager\.env trên máy của bạn (không ghi đè khi đã tồn tại). Không đưa .env thực hoặc password vào dist/bộ cài. API tự bật trong tiến trình desktop trên 127.0.0.1:5050; đóng app sẽ đóng API do app tạo. Tắt API chạy tay trước khi thử. Nếu đã có dịch vụ dùng cổng, app không chiếm cổng và không tắt dịch vụ đó.

## 2. Biên dịch bộ cài Windows (Inno Setup 6/7)
Cài Inno Setup bằng trang chính thức https://jrsoftware.org/isinfo.php (bản ổn định).
Sau khi cài, chạy:
```powershell
python finalize_project.py installer
```
Nếu không tìm thấy ISCC.exe:
```powershell
python finalize_project.py installer --iscc "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

Kết quả: release_output/setup/StudentGradeManager_Setup.exe.
Bộ cài theo từng tài khoản Windows, có shortcut Start Menu/desktop và gỡ cài đặt.
Không cài MySQL hoặc nhập SQL tự động. Không xóa CSDL hoặc file .env riêng khi gỡ.
File exe do bạn build chưa ký số; Windows có thể hiện cảnh báo, chỉ chạy bản do bạn tự tạo.

## 3. Chuẩn bị database khi bàn giao sang máy khác
- Cài, khởi động MySQL 8.4 (hoặc bản đã được kiểm thử).
- Với máy đang làm: KHÔNG import lại schema. Giữ nguyên MySQL hiện tại.
- Nếu cần nộp schema: chạy .\export_schema.ps1. Nếu PowerShell chặn script, chạy trong cửa sổ mới với powershell -NoProfile -ExecutionPolicy Bypass -File .\export_schema.ps1; đây là chính sách chỉ cho tiến trình này.
- Nhập mật khẩu MySQL tại prompt của mysqldump, không ghi trong command; file schema_*.sql không chứa các bản ghi người dùng hoặc điểm.
- Ở máy mới, chọn một MySQL mới/trống rồi mở schema bằng MySQL Workbench, Execute. DDL mysqldump có thể DROP bảng: tuyệt đối không chạy trên CSDL đang dùng.
- Cấu hình .env của SOURCE trên máy mới, chạy python seed_admin.py khi bảng users còn trống; nhập CREATE và mật khẩu admin mới theo prompt. Dùng GUI tạo giảng viên và dữ liệu demo sau đó. Không chạy seed_admin.py trên CSDL đang dùng.
- Cài Setup.exe. Lần chạy đầu file .env mẫu sẽ được tạo trong %LOCALAPPDATA%\StudentGradeManager và mở bằng Notepad. Nhập thông số MySQL mới theo tên biến truyền từ dự án, lưu và mở app lại.
- Nếu chỉ demo trên máy hiện tại: không cần tạo tài khoản hay seed lại.

## 4. Nghiệm thu thủ công trên bản exe đã build và bản đã cài
| ID | Thao tác | Kết quả mong đợi |
|---|---|---|
| U01 | Đăng nhập sai mật khẩu | Không cho truy cập |
| U02 | Đăng nhập admin | Hiện chức năng của admin |
| U03 | Thêm / tìm / sửa / xóa sinh viên thử | Danh sách và MySQL đồng bộ |
| U04 | Thêm / sửa lớp, môn học, học kỳ | Lưu hợp lệ, kiểm tra trùng |
| U05 | Thêm lớp học phần và phân công hai giảng viên | Mỗi lớp có người phụ trách đúng |
| U06 | Đăng ký sinh viên vào học phần | Không tạo đăng ký trùng |
| U07 | Nhập 8, 7, 9 | Tổng kết 8.30, B, đạt |
| U08 | Nhập 0 và điểm ngoài 0–10 | Điểm 0 hợp lệ; ngoài khoảng bị từ chối |
| U09 | Bỏ trống 1 điểm | Chưa đủ điểm, không tính tỷ lệ đạt |
| U10 | Đăng nhập giảng viên A, xem lớp A/B | Chỉ được nhập/xem/thống kê lớp A |
| U11 | Lọc báo cáo, xuất Excel/PDF | Nội dung theo lọc, tiếng Việt đúng |
| U12 | Kết nối API trên exe | Health 200, đăng nhập, tải dữ liệu |
| U13 | Thử API với giảng viên | Không xem lớp khác / danh sách SV toàn hệ thống |
| U14 | Thoát app, mở lại | Đăng nhập lại, dữ liệu còn nguyên |
| U15 | Chạy Setup và thử shortcut | App mở không cần Python riêng |
| U16 | Gỡ bản cài thử (không gỡ MySQL) | Shortcut/app bị gỡ, MySQL và cấu hình riêng còn nguyên |

Dùng dữ liệu thử, không xóa dữ liệu quan trọng. Ghi PASS/FAIL dựa trên thao tác thực tế.
Lưu ảnh minh chứng: đăng nhập, CRUD sinh viên, phân công, nhập điểm, phân quyền, báo cáo, API, unittest, Setup.

## 5. Hồ sơ nộp bài
- Source Python (main.py, thư mục config, repositories, services, views, api, utils, models, tests), kèm script build và hướng dẫn.
- Schema SQL xuất từ CSDL thật; dữ liệu demo đã ẩn danh nếu cần, không nộp tài khoản/mật khẩu thật/hash.
- Setup.exe (phải chạy biên dịch trên Windows).
- Tài liệu hướng dẫn chi tiết .docx, kết quả test và ảnh minh chứng thực tế.
- Không nén .venv, .env, backup_* hoặc mật khẩu MySQL vào source nộp.
- Nộp file exe portable thì phải nén cả thư mục StudentGradeManager, không chỉ một file exe.

Sau khi đã chạy bộ cài, xuất schema, hoàn thiện DOCX (đặt ở thư mục gốc) và kiểm tra file source không chứa thông tin riêng, dùng:
```powershell
python package_submission.py
```
Nhập PACK để tạo ZIP hồ sơ nộp bài trong release_output. Script gom source theo danh sách cho phép, requirements theo phiên bản đang cài, schema-only, DOCX, Setup và log unit test mới nhất. Trước khi gửi, mở ZIP kiểm tra và thêm ảnh nghiệm thu thủ công đã ẩn thông tin riêng nếu cần.
