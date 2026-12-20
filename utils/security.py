import bcrypt


def hash_password(password):
    """Bam mat khau truoc khi luu vao MySQL."""

    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Mat khau vuot qua 72 byte.")

    return bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password, password_hash):
    """Kiem tra mat khau dang nhap."""

    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False