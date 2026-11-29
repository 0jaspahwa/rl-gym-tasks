from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

import store
from auth import User, current_user, require_role

app = FastAPI(title="Corvo policy service")


class NewRequest(BaseModel):
    item: str
    amount: int


@app.get("/health")
def health():
    return {"ok": True}


# ---------- policies ----------

@app.get("/policies")
def list_policies(user: User = Depends(current_user)):
    return list(store.POLICIES.values())


@app.get("/policies/{policy_id}")
def get_policy(policy_id: int, user: User = Depends(current_user)):
    if policy_id not in store.POLICIES:
        raise HTTPException(404, f"No policy {policy_id}.")
    return store.POLICIES[policy_id]


@app.post("/policies/{policy_id}/approve")
def approve_policy(policy_id: int, user: User = Depends(current_user)):
    require_role(user, "Procurement")
    policy = get_policy(policy_id, user)
    if policy["status"] != "draft":
        raise HTTPException(409, f"Policy {policy_id} is {policy['status']}; only a draft can be approved.")
    for other in store.POLICIES.values():
        if other["status"] == "approved":
            other["status"] = "superseded"
    policy["status"] = "approved"
    store.log(user, "approve_policy", str(policy_id))
    return policy


@app.post("/policies/{policy_id}/withdraw")
def withdraw_policy(policy_id: int, user: User = Depends(current_user)):
    require_role(user, "Procurement")
    policy = get_policy(policy_id, user)
    if policy["status"] != "approved":
        raise HTTPException(409, f"Policy {policy_id} is {policy['status']}; only the approved one can be withdrawn.")
    policy["status"] = "withdrawn"
    store.log(user, "withdraw_policy", str(policy_id))
    return policy


# ---------- purchase requests ----------

@app.get("/requests")
def list_requests(user: User = Depends(current_user)):
    return list(store.REQUESTS.values())


@app.post("/requests", status_code=201)
def create_request(body: NewRequest, user: User = Depends(current_user)):
    request_id = store.next_id(store.REQUESTS)
    store.REQUESTS[request_id] = {
        "id": request_id,
        "item": body.item,
        "amount": body.amount,
        "status": "open",
        "requested_by": user.name,
    }
    store.log(user, "create_request", str(request_id))
    return store.REQUESTS[request_id]


@app.post("/requests/{request_id}/approve")
def approve_request(request_id: int, user: User = Depends(current_user)):
    require_role(user, "Buyer", "Procurement")
    if request_id not in store.REQUESTS:
        raise HTTPException(404, f"No request {request_id}.")
    store.REQUESTS[request_id]["status"] = "approved"
    store.log(user, "approve_request", str(request_id))
    return store.REQUESTS[request_id]


@app.get("/audit")
def audit(user: User = Depends(current_user)):
    require_role(user, "Buyer", "Procurement")
    return store.AUDIT
