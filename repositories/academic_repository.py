"""Truy van lop hoc phan va dang ky hoc phan."""
from config.database import fetch_all, fetch_one, execute_query


def list_sections(keyword="", lecturer_id=None):
    pattern = f"%{keyword}%"
    query = """
        SELECT cs.section_id, cs.section_code, cs.section_name, cs.subject_id,
               cs.semester_id, cs.lecturer_id, sub.subject_code, sub.subject_name,
               sem.semester_name, sem.academic_year, u.username AS lecturer_username,
               u.full_name AS lecturer_name,
               (SELECT COUNT(*) FROM enrollments e WHERE e.section_id = cs.section_id) AS enrollment_count
        FROM course_sections cs
        JOIN subjects sub ON cs.subject_id = sub.subject_id
        JOIN semesters sem ON cs.semester_id = sem.semester_id
        LEFT JOIN users u ON cs.lecturer_id = u.user_id
        WHERE (cs.section_code LIKE %s OR cs.section_name LIKE %s
            OR sub.subject_code LIKE %s OR sub.subject_name LIKE %s
            OR sem.semester_name LIKE %s OR sem.academic_year LIKE %s
            OR u.full_name LIKE %s OR u.username LIKE %s)
    """
    params = [pattern] * 8
    if lecturer_id is not None:
        query += " AND cs.lecturer_id = %s"
        params.append(lecturer_id)
    return fetch_all(query + " ORDER BY sem.academic_year DESC, cs.section_code", tuple(params))


def get_section(section_id):
    return fetch_one("""
        SELECT cs.section_id, cs.section_code, cs.section_name, cs.subject_id,
               cs.semester_id, cs.lecturer_id,
               (SELECT COUNT(*) FROM enrollments e WHERE e.section_id = cs.section_id) AS enrollment_count
        FROM course_sections cs WHERE cs.section_id = %s LIMIT 1
    """, (section_id,))


def list_subjects():
    return fetch_all("SELECT subject_id, subject_code, subject_name FROM subjects ORDER BY subject_code")


def list_semesters():
    return fetch_all("SELECT semester_id, semester_name, academic_year FROM semesters ORDER BY academic_year DESC, semester_name")


def list_lecturers():
    return fetch_all("""
        SELECT u.user_id, u.username, u.full_name, u.is_active
        FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE r.role_name = 'LECTURER' ORDER BY u.username
    """)


def get_lecturer(lecturer_id):
    return fetch_one("""
        SELECT u.user_id, u.is_active FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE r.role_name = 'LECTURER' AND u.user_id = %s LIMIT 1
    """, (lecturer_id,))


def add_section(values):
    return execute_query("""
        INSERT INTO course_sections (section_code, section_name, subject_id, semester_id, lecturer_id)
        VALUES (%s, %s, %s, %s, %s)
    """, values)


def update_section(section_id, values):
    return execute_query("""
        UPDATE course_sections cs
        SET section_code = %s, section_name = %s, subject_id = %s,
            semester_id = %s, lecturer_id = %s
        WHERE cs.section_id = %s
          AND ((cs.subject_id = %s AND cs.semester_id = %s)
            OR NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.section_id = cs.section_id))
    """, (*values, section_id, values[2], values[3]))


def delete_section(section_id):
    return execute_query("DELETE FROM course_sections WHERE section_id = %s", (section_id,))


def list_students():
    return fetch_all("""
        SELECT student_id, student_code, full_name, is_active
        FROM students ORDER BY student_code
    """)


def get_student(student_id):
    return fetch_one("SELECT student_id, is_active FROM students WHERE student_id = %s LIMIT 1", (student_id,))


def list_enrollments(keyword="", lecturer_id=None):
    pattern = f"%{keyword}%"
    query = """
        SELECT e.enrollment_id, e.student_id, e.section_id, e.enrollment_date,
               s.student_code, s.full_name, cs.section_code, cs.section_name,
               sub.subject_name, sem.semester_name, sem.academic_year,
               g.grade_id
        FROM enrollments e
        JOIN students s ON e.student_id = s.student_id
        JOIN course_sections cs ON e.section_id = cs.section_id
        JOIN subjects sub ON cs.subject_id = sub.subject_id
        JOIN semesters sem ON cs.semester_id = sem.semester_id
        LEFT JOIN grades g ON e.enrollment_id = g.enrollment_id
        WHERE (s.student_code LIKE %s OR s.full_name LIKE %s
            OR cs.section_code LIKE %s OR cs.section_name LIKE %s
            OR sub.subject_name LIKE %s OR sem.academic_year LIKE %s
            OR sem.semester_name LIKE %s)
    """
    params = [pattern] * 7
    if lecturer_id is not None:
        query += " AND cs.lecturer_id = %s"
        params.append(lecturer_id)
    return fetch_all(query + " ORDER BY cs.section_code, s.student_code", tuple(params))


def get_enrollment(enrollment_id):
    return fetch_one("""
        SELECT e.enrollment_id, e.student_id, e.section_id, g.grade_id
        FROM enrollments e LEFT JOIN grades g ON e.enrollment_id = g.enrollment_id
        WHERE e.enrollment_id = %s LIMIT 1
    """, (enrollment_id,))


def add_enrollment(student_id, section_id):
    return execute_query("INSERT INTO enrollments (student_id, section_id) VALUES (%s, %s)", (student_id, section_id))


def update_enrollment(enrollment_id, student_id, section_id):
    return execute_query("""
        UPDATE enrollments e LEFT JOIN grades g ON e.enrollment_id = g.enrollment_id
        SET e.student_id = %s, e.section_id = %s
        WHERE e.enrollment_id = %s AND g.grade_id IS NULL
    """, (student_id, section_id, enrollment_id))


def delete_enrollment(enrollment_id):
    return execute_query("DELETE FROM enrollments WHERE enrollment_id = %s", (enrollment_id,))
