from config.database import get_connection, fetch_all
from mysql.connector import Error


def main():
    try:
        connection = get_connection()

        print("=" * 55)
        print("STUDENT GRADE MANAGER")
        print("=" * 55)

        try:
            print("Ket noi MySQL thanh cong!")
            print("MySQL Version:", connection.server_info)
        finally:
            connection.close()

        query = """
            SELECT
                s.student_code,
                s.full_name,
                c.class_code
            FROM students s
            JOIN classes c
                ON s.class_id = c.class_id
            ORDER BY s.student_code
        """

        students = fetch_all(query)

        print("\nDANH SACH SINH VIEN")
        print("-" * 55)

        for student in students:
            print(
                student["student_code"],
                "|",
                student["full_name"],
                "|",
                student["class_code"]
            )

        print("-" * 55)
        print("Tong so sinh vien:", len(students))

    except Error as e:
        print("Loi MySQL:", e)


if __name__ == "__main__":
    main()