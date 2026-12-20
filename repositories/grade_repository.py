"""Truy van va luu diem; MySQL tu tinh total_score."""
from config.database import fetch_all, fetch_one, get_connection


def get_section_scope(section_id):
    return fetch_one("""
        SELECT section_id, lecturer_id FROM course_sections
        WHERE section_id = %s LIMIT 1
    """, (section_id,))


def list_grade_rows(section_id, keyword="", lecturer_id=None):
    pattern = f"%{keyword}%"
    query = """
        SELECT e.enrollment_id, s.student_code, s.full_name, c.class_code,
               g.grade_id, g.attendance_score, g.midterm_score, g.final_score,
               g.total_score, g.note, g.updated_at, u.full_name AS updated_by_name
        FROM enrollments e
        JOIN students s ON e.student_id = s.student_id
        JOIN classes c ON s.class_id = c.class_id
        JOIN course_sections cs ON e.section_id = cs.section_id
        LEFT JOIN grades g ON e.enrollment_id = g.enrollment_id
        LEFT JOIN users u ON g.updated_by = u.user_id
        WHERE e.section_id = %s AND (s.student_code LIKE %s OR s.full_name LIKE %s OR c.class_code LIKE %s)
    """
    params = [section_id, pattern, pattern, pattern]
    if lecturer_id is not None:
        query += " AND cs.lecturer_id = %s"
        params.append(lecturer_id)
    return fetch_all(query + " ORDER BY s.student_code", tuple(params))


def _authorize_locked(cursor, actor_id, expected_role, enrollment_id, admin_only=False):
    # Transactional recheck: lock actor + assigned course section while saving.
    cursor.execute("""
        SELECT u.is_active, r.role_name
        FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE u.user_id = %s LIMIT 1 FOR UPDATE
    """, (actor_id,))
    actor = cursor.fetchone()
    if not actor or not actor["is_active"] or actor["role_name"] != expected_role:
        raise PermissionError("Tài khoản không còn quyền truy cập. Vui lòng đăng nhập lại.")
    role = actor["role_name"]
    if role not in ("ADMIN", "LECTURER") or (admin_only and role != "ADMIN"):
        raise PermissionError("Bạn không có quyền thực hiện thao tác này.")
    cursor.execute("""
        SELECT e.enrollment_id, cs.lecturer_id
        FROM enrollments e JOIN course_sections cs ON e.section_id = cs.section_id
        WHERE e.enrollment_id = %s LIMIT 1 FOR UPDATE
    """, (enrollment_id,))
    enrollment = cursor.fetchone()
    if not enrollment:
        raise ValueError("Sinh viên không còn đăng ký học phần này.")
    if role == "LECTURER" and enrollment["lecturer_id"] != actor_id:
        raise PermissionError("Bạn chỉ được nhập điểm cho lớp học phần được phân công.")


def _write(actor_id, expected_role, enrollment_id, action, values=None):
    db = get_connection()
    try:
        db.start_transaction()
        cursor = db.cursor(dictionary=True)
        try:
            _authorize_locked(cursor, actor_id, expected_role, enrollment_id, admin_only=action == "delete")
            if action == "save":
                attendance, midterm, final, note = values
                cursor.execute("""
                    INSERT INTO grades (enrollment_id, attendance_score, midterm_score, final_score, note, updated_by)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE attendance_score = %s, midterm_score = %s,
                         final_score = %s, note = %s, updated_by = %s
                """, (enrollment_id, attendance, midterm, final, note, actor_id,
                      attendance, midterm, final, note, actor_id))
                affected = cursor.rowcount
            else:
                cursor.execute("DELETE FROM grades WHERE enrollment_id = %s", (enrollment_id,))
                affected = cursor.rowcount
            db.commit()
            return affected
        except Exception:
            db.rollback()
            raise
        finally:
            cursor.close()
    finally:
        db.close()


def save_grade(actor_id, expected_role, enrollment_id, values):
    return _write(actor_id, expected_role, enrollment_id, "save", values)


def delete_grade(actor_id, expected_role, enrollment_id):
    return _write(actor_id, expected_role, enrollment_id, "delete")
