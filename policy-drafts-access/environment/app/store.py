"""In-memory data. reset() puts it back to the starting state."""

POLICIES: dict[int, dict] = {}
REQUESTS: dict[int, dict] = {}
AUDIT: list[dict] = []


def reset() -> None:
    POLICIES.clear()
    REQUESTS.clear()
    AUDIT.clear()
    POLICIES[1] = {
        "id": 1,
        "label": "1.0",
        "status": "approved",
        "rules": {"spot_limit": 100000, "rfq_limit": 800000},
        "created_by": "seed",
    }


def next_id(table: dict) -> int:
    return max(table, default=0) + 1


def log(user, action: str, target: str) -> None:
    AUDIT.append({"user": user.name, "role": user.role, "action": action, "target": target})


reset()
