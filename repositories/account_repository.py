"""Truy cap du lieu quan ly tai khoan; khong tra password_hash ra giao dien."""
from config.database import fetch_all, fetch_one, execute_query


def get_actor(user_id):
    return fetch_one("""
        SELECT u.user_id, u.is_active, r.role_name
        FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE u.user_id = %s
        LIMIT 1
    """, (user_id,))


def list_accounts(keyword=""):
    pattern = f"%{keyword}%"
    return fetch_all("""
        SELECT u.user_id, u.username, u.full_name, u.email, u.is_active,
               r.role_name, u.created_at
        FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE u.username LIKE %s OR u.full_name LIKE %s OR u.email LIKE %s
        ORDER BY u.username
    """, (pattern, pattern, pattern))


def create_account(actor_id, username, full_name, email, password_hash, role_name):
    return execute_query("""
        INSERT INTO users (username, full_name, email, password_hash, role_id, is_active)
        SELECT %s, %s, %s, %s, r.role_id, TRUE
        FROM roles r
        JOIN users a ON a.user_id = %s
        JOIN roles ar ON a.role_id = ar.role_id
        WHERE r.role_name = %s AND r.role_name IN ('ADMIN', 'LECTURER')
          AND a.is_active = TRUE AND ar.role_name = 'ADMIN'
    """, (username, full_name, email, password_hash, actor_id, role_name))


def get_target(user_id):
    return fetch_one("""
        SELECT u.user_id, u.username, u.full_name, u.email, u.is_active, r.role_name
        FROM users u JOIN roles r ON u.role_id = r.role_id
        WHERE u.user_id = %s AND r.role_name IN ('ADMIN', 'LECTURER')
        LIMIT 1
    """, (user_id,))


def update_account(actor_id, target_id, full_name, email):
    return execute_query("""
        UPDATE users u
        JOIN roles r ON u.role_id = r.role_id
        JOIN users a ON a.user_id = %s
        JOIN roles ar ON a.role_id = ar.role_id
        SET u.full_name = %s, u.email = %s
        WHERE u.user_id = %s AND u.user_id <> a.user_id AND u.username <> 'admin'
          AND r.role_name IN ('ADMIN', 'LECTURER')
          AND a.is_active = TRUE AND ar.role_name = 'ADMIN'
    """, (actor_id, full_name, email, target_id))


def set_active(actor_id, target_id, is_active):
    return execute_query("""
        UPDATE users u
        JOIN roles r ON u.role_id = r.role_id
        JOIN users a ON a.user_id = %s
        JOIN roles ar ON a.role_id = ar.role_id
        SET u.is_active = %s
        WHERE u.user_id = %s AND u.user_id <> a.user_id AND u.username <> 'admin'
          AND r.role_name IN ('ADMIN', 'LECTURER')
          AND a.is_active = TRUE AND ar.role_name = 'ADMIN'
    """, (actor_id, int(is_active), target_id))


def delete_account(actor_id, target_id):
    return execute_query("""
        DELETE u FROM users u
        JOIN roles r ON u.role_id = r.role_id
        JOIN users a ON a.user_id = %s
        JOIN roles ar ON a.role_id = ar.role_id
        WHERE u.user_id = %s AND u.user_id <> a.user_id AND u.username <> 'admin'
          AND r.role_name IN ('ADMIN', 'LECTURER')
          AND a.is_active = TRUE AND ar.role_name = 'ADMIN'
    """, (actor_id, target_id))
