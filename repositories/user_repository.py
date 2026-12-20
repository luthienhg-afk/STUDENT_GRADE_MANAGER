from config.database import fetch_one


def find_by_username(username):

    query = """
        SELECT
            u.user_id,
            u.username,
            u.password_hash,
            u.full_name,
            u.email,
            u.is_active,
            r.role_name
        FROM users u
        JOIN roles r
            ON u.role_id = r.role_id
        WHERE u.username = %s
    """

    return fetch_one(query, (username,))