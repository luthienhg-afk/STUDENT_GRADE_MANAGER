CREATE USER IF NOT EXISTS 'grade_app'@'localhost'
IDENTIFIED BY 'YOUR_PASSWORD';

GRANT SELECT, INSERT, UPDATE, DELETE
ON student_grade_manager.*
TO 'grade_app'@'localhost';

SHOW GRANTS FOR 'grade_app'@'localhost';