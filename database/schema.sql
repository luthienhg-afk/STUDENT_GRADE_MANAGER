CREATE DATABASE IF NOT EXISTS student_grade_manager
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE student_grade_manager;

-- ==========================================
-- 1. BANG VAI TRO
-- ==========================================

CREATE TABLE IF NOT EXISTS roles (
    role_id INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255)
);

-- ==========================================
-- 2. BANG TAI KHOAN
-- ==========================================

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE,
    role_id INT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (role_id) REFERENCES roles(role_id)
);

-- ==========================================
-- 3. BANG LOP SINH VIEN
-- ==========================================

CREATE TABLE IF NOT EXISTS classes (
    class_id INT AUTO_INCREMENT PRIMARY KEY,
    class_code VARCHAR(20) NOT NULL UNIQUE,
    class_name VARCHAR(100) NOT NULL,
    major VARCHAR(100),
    academic_year VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 4. BANG SINH VIEN
-- ==========================================

CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    student_code VARCHAR(20) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    date_of_birth DATE,
    gender ENUM('Nam', 'Nữ', 'Khác'),
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(15),
    address VARCHAR(255),
    class_id INT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (class_id) REFERENCES classes(class_id)
);

-- ==========================================
-- 5. BANG MON HOC
-- ==========================================

CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    subject_code VARCHAR(20) NOT NULL UNIQUE,
    subject_name VARCHAR(100) NOT NULL,
    credits INT NOT NULL,
    description VARCHAR(255),

    CHECK (credits > 0)
);

-- ==========================================
-- 6. BANG HOC KY
-- ==========================================

CREATE TABLE IF NOT EXISTS semesters (
    semester_id INT AUTO_INCREMENT PRIMARY KEY,
    semester_name VARCHAR(50) NOT NULL,
    academic_year VARCHAR(20) NOT NULL,
    start_date DATE,
    end_date DATE,

    UNIQUE (semester_name, academic_year),
    CHECK (end_date >= start_date)
);

-- ==========================================
-- 7. BANG LOP HOC PHAN
-- ==========================================

CREATE TABLE IF NOT EXISTS course_sections (
    section_id INT AUTO_INCREMENT PRIMARY KEY,
    section_code VARCHAR(30) NOT NULL UNIQUE,
    section_name VARCHAR(100) NOT NULL,
    subject_id INT NOT NULL,
    semester_id INT NOT NULL,
    lecturer_id INT,

    FOREIGN KEY (subject_id)
        REFERENCES subjects(subject_id),

    FOREIGN KEY (semester_id)
        REFERENCES semesters(semester_id),

    FOREIGN KEY (lecturer_id)
        REFERENCES users(user_id)
);

-- ==========================================
-- 8. BANG DANG KY HOC PHAN
-- ==========================================

CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    section_id INT NOT NULL,
    enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (student_id, section_id),

    FOREIGN KEY (student_id)
        REFERENCES students(student_id),

    FOREIGN KEY (section_id)
        REFERENCES course_sections(section_id)
);

-- ==========================================
-- 9. BANG DIEM THI
-- ==========================================

CREATE TABLE IF NOT EXISTS grades (
    grade_id INT AUTO_INCREMENT PRIMARY KEY,
    enrollment_id INT NOT NULL UNIQUE,

    attendance_score DECIMAL(4,2),
    midterm_score DECIMAL(4,2),
    final_score DECIMAL(4,2),

    total_score DECIMAL(4,2)
        GENERATED ALWAYS AS (
            ROUND(
                attendance_score * 0.10 +
                midterm_score * 0.30 +
                final_score * 0.60,
                2
            )
        ) STORED,

    note VARCHAR(255),
    updated_by INT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (enrollment_id)
        REFERENCES enrollments(enrollment_id),

    FOREIGN KEY (updated_by)
        REFERENCES users(user_id),

    CHECK (attendance_score BETWEEN 0 AND 10),
    CHECK (midterm_score BETWEEN 0 AND 10),
    CHECK (final_score BETWEEN 0 AND 10)
);

-- KIEM TRA CAC BANG

SHOW TABLES;