"""Chỉ đọc dữ liệu bảng điểm, một dòng tương ứng một đăng ký học phần."""
from config.database import fetch_all


def list_report_rows(semester_id=None, subject_id=None, section_id=None, keyword="", lecturer_id=None):
    query = """
        SELECT e.enrollment_id, s.student_id, s.student_code, s.full_name,
               c.class_code, cs.section_code, cs.section_name, sub.subject_name,
               sem.semester_name, sem.academic_year, u.full_name AS lecturer_name,
               g.grade_id, g.attendance_score, g.midterm_score, g.final_score,
               g.total_score, g.note
        FROM enrollments e
        JOIN students s ON e.student_id = s.student_id
        JOIN classes c ON s.class_id = c.class_id
        JOIN course_sections cs ON e.section_id = cs.section_id
        JOIN subjects sub ON cs.subject_id = sub.subject_id
        JOIN semesters sem ON cs.semester_id = sem.semester_id
        LEFT JOIN users u ON cs.lecturer_id = u.user_id
        LEFT JOIN grades g ON e.enrollment_id = g.enrollment_id
        WHERE 1 = 1
    """
    params = []
    for value, condition in (
        (semester_id, "cs.semester_id = %s"),
        (subject_id, "cs.subject_id = %s"),
        (section_id, "cs.section_id = %s"),
        (lecturer_id, "cs.lecturer_id = %s"),
    ):
        if value is not None:
            query += " AND " + condition
            params.append(value)
    if keyword:
        pattern = f"%{keyword}%"
        query += " AND (s.student_code LIKE %s OR s.full_name LIKE %s OR c.class_code LIKE %s)"
        params.extend([pattern] * 3)
    query += " ORDER BY sem.academic_year DESC, sem.semester_name, cs.section_code, s.student_code"
    return fetch_all(query, tuple(params))
