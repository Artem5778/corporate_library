"""Server-side document access policy."""

PRIVILEGED_ROLES = {"librarian", "admin"}


def can_read(document: dict, user: dict) -> bool:
    """Return whether the authenticated user may read a document."""
    roles = set(user.get("roles", []))
    return (
        document.get("owner_id") == user.get("sub")
        or document.get("visibility") == "shared"
        or bool(roles & PRIVILEGED_ROLES)
    )


def can_publish_shared(user: dict) -> bool:
    return bool(set(user.get("roles", [])) & PRIVILEGED_ROLES)
