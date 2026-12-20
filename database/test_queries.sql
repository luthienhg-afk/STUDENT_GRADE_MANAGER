USE student_grade_manager;

SELECT
    s.student_code AS 'Mã sinh viên',
    s.full_name AS 'Họ và tên',
    sub.subject_name AS 'Môn học',
    g.attendance_score AS 'Chuyên cần',
    g.midterm_score AS 'Giữa kỳ',
    g.final_score AS 'Cuối kỳ',
    g.total_score AS 'Tổng kết',

    CASE
        WHEN g.total_score IS NULL THEN 'Chưa có điểm'
        WHEN g.total_score >= 4 THEN 'Đạt'
        ELSE 'Không đạt'
    END AS 'Kết quả'

FROM grades g

JOIN enrollments e
    ON g.enrollment_id = e.enrollment_id

JOIN students s
    ON e.student_id = s.student_id

JOIN course_sections cs
    ON e.section_id = cs.section_id

JOIN subjects sub
    ON cs.subject_id = sub.subject_id

ORDER BY s.student_code;