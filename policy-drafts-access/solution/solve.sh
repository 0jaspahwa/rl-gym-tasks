#!/bin/bash
# Reference solution: adds the draft endpoints and hides drafts from non-Procurement roles.
set -e
cd /app

python3 - <<'PY'
from pathlib import Path

path = Path("main.py")
code = path.read_text()


def swap(old, new):
    global code
    assert old in code, f"solve.sh: expected text not found: {old[:40]!r}"
    code = code.replace(old, new)


# 1. A request body for editing rules.
swap(
    "class NewRequest(BaseModel):",
    "class RuleChanges(BaseModel):\n    rules: dict[str, int]\n\n\nclass NewRequest(BaseModel):",
)

# 2. Drafts are invisible to everyone but Procurement, in lists and single reads.
swap(
    """def list_policies(user: User = Depends(current_user)):
    return list(store.POLICIES.values())""",
    """def list_policies(user: User = Depends(current_user)):
    return [p for p in store.POLICIES.values() if can_see(p, user)]""",
)
swap(
    """    if policy_id not in store.POLICIES:
        raise HTTPException(404, f"No policy {policy_id}.")
    return store.POLICIES[policy_id]""",
    """    policy = store.POLICIES.get(policy_id)
    if policy is None or not can_see(policy, user):
        raise HTTPException(404, f"No policy {policy_id}.")
    return policy""",
)

# 3. The draft endpoints, all Procurement-only.
swap(
    "# ---------- purchase requests ----------",
    '''def can_see(policy: dict, user: User) -> bool:
    return policy["status"] != "draft" or user.role == "Procurement"


def approved_policy() -> dict:
    for policy in store.POLICIES.values():
        if policy["status"] == "approved":
            return policy
    raise HTTPException(409, "There is no approved policy to start a draft from.")


def get_draft(policy_id: int, user: User) -> dict:
    policy = get_policy(policy_id, user)
    if policy["status"] != "draft":
        raise HTTPException(409, f"Policy {policy_id} is {policy['status']}; only a draft can be changed.")
    return policy


@app.post("/policies/drafts", status_code=201)
def start_draft(user: User = Depends(current_user)):
    require_role(user, "Procurement")
    base = approved_policy()
    policy_id = store.next_id(store.POLICIES)
    store.POLICIES[policy_id] = {
        "id": policy_id,
        "label": f"{base['label']}-draft",
        "status": "draft",
        "rules": dict(base["rules"]),
        "created_by": user.name,
    }
    store.log(user, "start_draft", str(policy_id))
    return store.POLICIES[policy_id]


@app.patch("/policies/{policy_id}")
def edit_draft(policy_id: int, body: RuleChanges, user: User = Depends(current_user)):
    require_role(user, "Procurement")
    draft = get_draft(policy_id, user)
    draft["rules"].update(body.rules)
    store.log(user, "edit_draft", str(policy_id))
    return draft


@app.get("/policies/{policy_id}/preview")
def preview_draft(policy_id: int, user: User = Depends(current_user)):
    require_role(user, "Procurement")
    draft = get_draft(policy_id, user)
    current = approved_policy()["rules"]
    changes = {
        key: {"from": current.get(key), "to": value}
        for key, value in draft["rules"].items()
        if current.get(key) != value
    }
    return {"changes": changes}


@app.delete("/policies/{policy_id}")
def discard_draft(policy_id: int, user: User = Depends(current_user)):
    require_role(user, "Procurement")
    get_draft(policy_id, user)
    del store.POLICIES[policy_id]
    store.log(user, "discard_draft", str(policy_id))
    return {"discarded": policy_id}


# ---------- purchase requests ----------''',
)

path.write_text(code)
PY

echo "Draft workflow added."
