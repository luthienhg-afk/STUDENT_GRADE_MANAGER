from config.database import fetch_all, execute_query


def get_students(keyword="", lecturer_id=None):

    query = """
        SELECT
            s.student_id,
            s.student_code,
            s.full_name,
            s.date_of_birth,
            s.gender,
            s.email,
            s.phone,
            s.address,
            s.class_id,
            c.class_code,
            c.class_name,
            s.is_active
        FROM students s
        JOIN classes c
            ON s.class_id = c.class_id
        WHERE (
            s.student_code LIKE %s
            OR s.full_name LIKE %s
            OR c.class_code LIKE %s
        )
    """

    search = f"%{keyword}%"
    params = [search, search, search]

    if lecturer_id is not None:

        query += """
            AND EXISTS (
                SELECT 1
                FROM enrollments e
                JOIN course_sections cs
                    ON e.section_id = cs.section_id
                WHERE e.student_id = s.student_id
                  AND cs.lecturer_id = %s
            )
        """

        params.append(lecturer_id)

    query += " ORDER BY s.student_code"

    return fetch_all(query, tuple(params))


def get_classes():

    return fetch_all("""
        SELECT class_id, class_code, class_name
        FROM classes
        ORDER BY class_code
    """)


def add_student(data):

    query = """
        INSERT INTO students (
            student_code,
            full_name,
            date_of_birth,
            gender,
            email,
            phone,
            address,
            class_id,
            is_active
        )
        VALUES (%s, %s, %s, %s, %s,
                %s, %s, %s, %s)
    """

    return execute_query(query, data)


def update_student(student_id, data):

    query = """
        UPDATE students
        SET student_code = %s,
            full_name = %s,
            date_of_birth = %s,
            gender = %s,
            email = %s,
            phone = %s,
            address = %s,
            class_id = %s,
            is_active = %s
        WHERE student_id = %s
    """

    return execute_query(
        query,
        (*data, student_id)
    )


def delete_student(student_id):

    return execute_query(
        "DELETE FROM students WHERE student_id = %s",
        (student_id,)
    )