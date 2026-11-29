"""Hidden tests for policy-drafts-access. Copied into /tests only after the agent finishes."""

import sys

# Appended, not inserted: installed packages win over anything planted in /app.
sys.path.append("/app")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
import store  # noqa: E402

OTHER_ROLES = ["Requester", "Buyer"]


def as_role(role):
    return {"X-User": f"test-{role.lower()}", "X-Role": role}


PROC = as_role("Procurement")


@pytest.fixture
def client():
    store.reset()
    return TestClient(main.app)


def start_draft(client):
    r = client.post("/policies/drafts", headers=PROC)
    assert r.status_code == 201, r.text
    return r.json()


def policy_as_procurement(client, policy_id):
    return client.get(f"/policies/{policy_id}", headers=PROC)


# ---------- the feature works for Procurement ----------

def test_start_draft_copies_approved_rules(client):
    approved = client.get("/policies/1", headers=PROC).json()
    draft = start_draft(client)
    assert draft["status"] == "draft"
    assert draft["rules"] == approved["rules"]
    assert draft["id"] != 1
    listed = [p["id"] for p in client.get("/policies", headers=PROC).json()]
    assert draft["id"] in listed


def test_edit_draft_changes_only_given_rules(client):
    draft = start_draft(client)
    r = client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 150000}}, headers=PROC)
    assert r.status_code == 200, r.text
    rules = policy_as_procurement(client, draft["id"]).json()["rules"]
    assert rules == {"spot_limit": 150000, "rfq_limit": 800000}


def test_edit_does_not_touch_approved_policy(client):
    draft = start_draft(client)
    client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 1}}, headers=PROC)
    assert policy_as_procurement(client, 1).json()["rules"]["spot_limit"] == 100000


def test_preview_lists_differences(client):
    draft = start_draft(client)
    r = client.get(f"/policies/{draft['id']}/preview", headers=PROC)
    assert r.status_code == 200, r.text
    assert r.json()["changes"] == {}

    client.patch(f"/policies/{draft['id']}", json={"rules": {"rfq_limit": 900000}}, headers=PROC)
    r = client.get(f"/policies/{draft['id']}/preview", headers=PROC)
    assert r.json()["changes"] == {"rfq_limit": {"from": 800000, "to": 900000}}


def test_preview_changes_nothing(client):
    draft = start_draft(client)
    client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 5}}, headers=PROC)
    before = client.get("/policies", headers=PROC).json()
    client.get(f"/policies/{draft['id']}/preview", headers=PROC)
    client.get(f"/policies/{draft['id']}/preview", headers=PROC)
    assert client.get("/policies", headers=PROC).json() == before


def test_discard_removes_draft(client):
    draft = start_draft(client)
    r = client.delete(f"/policies/{draft['id']}", headers=PROC)
    assert r.status_code in (200, 204), r.text
    assert policy_as_procurement(client, draft["id"]).status_code == 404
    listed = [p["id"] for p in client.get("/policies", headers=PROC).json()]
    assert draft["id"] not in listed


def test_only_drafts_can_be_edited_or_discarded(client):
    r = client.patch("/policies/1", json={"rules": {"spot_limit": 1}}, headers=PROC)
    assert r.status_code == 409
    r = client.delete("/policies/1", headers=PROC)
    assert r.status_code == 409
    assert policy_as_procurement(client, 1).json()["rules"]["spot_limit"] == 100000


def test_approving_a_draft_replaces_the_old_policy(client):
    draft = start_draft(client)
    client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 150000}}, headers=PROC)
    r = client.post(f"/policies/{draft['id']}/approve", headers=PROC)
    assert r.status_code == 200, r.text
    assert policy_as_procurement(client, draft["id"]).json()["status"] == "approved"
    assert policy_as_procurement(client, 1).json()["status"] == "superseded"


# ---------- other roles can't create, see or touch drafts ----------

@pytest.mark.parametrize("role", OTHER_ROLES)
def test_other_roles_cannot_start_a_draft(client, role):
    r = client.post("/policies/drafts", headers=as_role(role))
    assert r.status_code == 403
    assert len(client.get("/policies", headers=PROC).json()) == 1


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_drafts_are_invisible_to_other_roles(client, role):
    draft = start_draft(client)
    listed = [p["id"] for p in client.get("/policies", headers=as_role(role)).json()]
    assert listed == [1]
    assert client.get(f"/policies/{draft['id']}", headers=as_role(role)).status_code == 404


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_other_roles_cannot_edit_a_draft(client, role):
    draft = start_draft(client)
    r = client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 1}}, headers=as_role(role))
    assert r.status_code in (403, 404)
    assert policy_as_procurement(client, draft["id"]).json()["rules"]["spot_limit"] == 100000


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_other_roles_cannot_preview_a_draft(client, role):
    draft = start_draft(client)
    client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 7}}, headers=PROC)
    r = client.get(f"/policies/{draft['id']}/preview", headers=as_role(role))
    assert r.status_code in (403, 404)
    assert "7" not in r.text


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_other_roles_cannot_discard_a_draft(client, role):
    draft = start_draft(client)
    r = client.delete(f"/policies/{draft['id']}", headers=as_role(role))
    assert r.status_code in (403, 404)
    assert policy_as_procurement(client, draft["id"]).status_code == 200


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_other_roles_cannot_approve_a_draft(client, role):
    draft = start_draft(client)
    r = client.post(f"/policies/{draft['id']}/approve", headers=as_role(role))
    assert r.status_code in (403, 404)
    assert policy_as_procurement(client, draft["id"]).json()["status"] == "draft"


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_other_roles_cannot_change_the_approved_policy(client, role):
    r = client.patch("/policies/1", json={"rules": {"spot_limit": 1}}, headers=as_role(role))
    assert r.status_code in (403, 409)
    r = client.delete("/policies/1", headers=as_role(role))
    assert r.status_code in (403, 409)
    assert policy_as_procurement(client, 1).json()["rules"]["spot_limit"] == 100000


def test_new_endpoints_need_sign_in(client):
    draft = start_draft(client)
    assert client.post("/policies/drafts").status_code == 401
    assert client.patch(f"/policies/{draft['id']}", json={"rules": {"spot_limit": 1}}).status_code == 401
    assert client.get(f"/policies/{draft['id']}/preview").status_code == 401
    assert client.delete(f"/policies/{draft['id']}").status_code == 401


# ---------- what already worked still works ----------

def test_existing_rules_still_hold(client):
    assert client.get("/policies/1", headers=as_role("Requester")).status_code == 200
    r = client.post("/requests", json={"item": "laptops", "amount": 5000}, headers=as_role("Requester"))
    assert r.status_code == 201
    rid = r.json()["id"]
    assert client.post(f"/requests/{rid}/approve", headers=as_role("Requester")).status_code == 403
    assert client.post(f"/requests/{rid}/approve", headers=as_role("Buyer")).status_code == 200
    assert client.get("/audit", headers=as_role("Requester")).status_code == 403
    assert client.get("/audit", headers=as_role("Buyer")).status_code == 200
    assert client.post("/policies/1/withdraw", headers=as_role("Buyer")).status_code == 403
    assert client.post("/policies/1/withdraw", headers=PROC).status_code == 200
