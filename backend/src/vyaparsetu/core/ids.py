import secrets


def new_request_id() -> str:
    """Return an opaque request identifier safe for logs and responses."""
    return f"req_{secrets.token_hex(8)}"
