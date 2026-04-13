from nicegui import app

USER_ACCOUNT_ID_KEY = "user_account_id"
ROLE_KEY = "role"
CANDIDATE_ID_KEY = "candidate_id"


def set_authenticated_user(
    *,
    user_account_id: int,
    role: str,
    candidate_id: int | None = None,
) -> None:
    """Store the current authenticated user in NiceGUI user storage."""
    app.storage.user[USER_ACCOUNT_ID_KEY] = user_account_id
    app.storage.user[ROLE_KEY] = role

    if candidate_id is None:
        app.storage.user.pop(CANDIDATE_ID_KEY, None)
        return

    app.storage.user[CANDIDATE_ID_KEY] = candidate_id


def clear_authenticated_user() -> None:
    """Remove the authenticated user information from NiceGUI user storage."""
    app.storage.user.pop(USER_ACCOUNT_ID_KEY, None)
    app.storage.user.pop(ROLE_KEY, None)
    app.storage.user.pop(CANDIDATE_ID_KEY, None)


def is_authenticated() -> bool:
    """Return whether a logged-in user is stored in NiceGUI user storage."""
    return USER_ACCOUNT_ID_KEY in app.storage.user


def get_user_account_id() -> int | None:
    """Return the current user account ID from NiceGUI user storage."""
    return app.storage.user.get(USER_ACCOUNT_ID_KEY)


def get_role() -> str | None:
    """Return the current user role from NiceGUI user storage."""
    return app.storage.user.get(ROLE_KEY)


def get_candidate_id() -> int | None:
    """Return the current candidate ID from NiceGUI user storage, if present."""
    return app.storage.user.get(CANDIDATE_ID_KEY)