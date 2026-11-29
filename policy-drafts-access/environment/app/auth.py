from dataclasses import dataclass

from fastapi import Header, HTTPException

ROLES = ("Requester", "Buyer", "Procurement")


@dataclass
class User:
    name: str
    role: str


def current_user(
    x_user: str | None = Header(default=None),
    x_role: str | None = Header(default=None),
) -> User:
    if not x_user:
        raise HTTPException(401, "Say who you are first: send the X-User header.")
    if x_role not in ROLES:
        raise HTTPException(401, f"Unknown role {x_role!r}. Use one of: {', '.join(ROLES)}.")
    return User(name=x_user, role=x_role)


def require_role(user: User, *allowed: str) -> None:
    if user.role not in allowed:
        needed = " or ".join(allowed)
        raise HTTPException(403, f"This needs the {needed} role; you are signed in as {user.role}.")
