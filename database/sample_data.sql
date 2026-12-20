USE student_grade_manager;

START TRANSACTION;

-- 1. THEM VAI TRO

INSERT INTO roles (role_name, description)
VALUES
('ADMIN', 'Quản trị viên hệ thống'),
('LECTURER', 'Giảng viên');

-- 2. THEM LOP SINH VIEN

INSERT INTO classes
(class_code, class_name, major, academic_year)
VALUES
('CNTT01', 'Công nghệ thông tin 01',
 'Công nghệ thông tin', '2025-2029'),

('CNTT02', 'Công nghệ thông tin 02',
 'Công nghệ thông tin', '2025-2029'),

('HTTT01', 'Hệ thống thông tin 01',
 'Hệ thống thông tin', '2025-2029');

-- 3. THEM SINH VIEN

INSERT INTO students
(student_code, full_name, date_of_birth,
 gender, email, phone, class_id)
VALUES
('SV001', 'Nguyễn Văn An', '2006-05-15',
 'Nam', 'sv001@example.com', '0900000001',
 (SELECT class_id FROM classes WHERE class_code = 'CNTT01')),

('SV002', 'Trần Minh Anh', '2006-08-20',
 'Nữ', 'sv002@example.com', '0900000002',
 (SELECT class_id FROM classes WHERE class_code = 'CNTT01')),

('SV003', 'Lê Hoàng Nam', '2006-03-12',
 'Nam', 'sv003@example.com', '0900000003',
 (SELECT class_id FROM classes WHERE class_code = 'CNTT01')),

('SV004', 'Phạm Thu Hà', '2006-11-25',
 'Nữ', 'sv004@example.com', '0900000004',
 (SELECT class_id FROM classes WHERE class_code = 'CNTT02')),

('SV005', 'Đỗ Đức Minh', '2006-07-10',
 'Nam', 'sv005@example.com', '0900000005',
 (SELECT class_id FROM classes WHERE class_code = 'HTTT01'));

-- 4. THEM MON HOC

INSERT INTO subjects
(subject_code, subject_name, credits)
VALUES
('PYTHON', 'Lập trình Python', 3),
('CSDL', 'Cơ sở dữ liệu', 3),
('PTTK', 'Phân tích thiết kế hệ thống', 3),
('KTPM', 'Kiểm thử phần mềm', 3),
('OOP', 'Lập trình hướng đối tượng', 3);

-- 5. THEM HOC KY

INSERT INTO semesters
(semester_name, academic_year, start_date, end_date)
VALUES
('Học kỳ 1', '2026-2027', '2026-09-01', '2026-12-31'),
('Học kỳ 2', '2026-2027', '2027-01-01', '2027-05-31');

-- 6. THEM LOP HOC PHAN

INSERT INTO course_sections
(section_code, section_name, subject_id, semester_id)
VALUES
(
    'PYTHON01',
    'Lập trình Python - Nhóm 01',
    (SELECT subject_id FROM subjects
     WHERE subject_code = 'PYTHON'),
    (SELECT semester_id FROM semesters
     WHERE semester_name = 'Học kỳ 1'
     AND academic_year = '2026-2027')
),
(
    'CSDL01',
    'Cơ sở dữ liệu - Nhóm 01',
    (SELECT subject_id FROM subjects
     WHERE subject_code = 'CSDL'),
    (SELECT semester_id FROM semesters
     WHERE semester_name = 'Học kỳ 1'
     AND academic_year = '2026-2027')
);

-- 7. DANG KY HOC PHAN CHO SINH VIEN

INSERT INTO enrollments (student_id, section_id)
SELECT students.student_id, course_sections.section_id
FROM students
CROSS JOIN course_sections
WHERE course_sections.section_code IN ('PYTHON01', 'CSDL01');

-- 8. THEM DIEM THI MAU

INSERT INTO grades
(enrollment_id, attendance_score, midterm_score, final_score)
SELECT
    e.enrollment_id,

    CASE s.student_code
        WHEN 'SV001' THEN 8
        WHEN 'SV002' THEN 9
        WHEN 'SV003' THEN 6
        WHEN 'SV004' THEN 7
        WHEN 'SV005' THEN 10
    END,

    CASE s.student_code
        WHEN 'SV001' THEN 7
        WHEN 'SV002' THEN 9
        WHEN 'SV003' THEN 5
        WHEN 'SV004' THEN 8
        WHEN 'SV005' THEN 9
    END,

    CASE s.student_code
        WHEN 'SV001' THEN 9
        WHEN 'SV002' THEN 8
        WHEN 'SV003' THEN 3
        WHEN 'SV004' THEN 8
        WHEN 'SV005' THEN NULL
    END

FROM enrollments e
JOIN students s
    ON e.student_id = s.student_id
JOIN course_sections cs
    ON e.section_id = cs.section_id
WHERE cs.section_code = 'PYTHON01';

COMMIT;