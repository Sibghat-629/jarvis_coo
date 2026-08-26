import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def make_headers(user_id: str):
    return {"X-User-ID": user_id}


def test_same_org_create_skill():
    response = client.post(
        "/skills",
        json={
            "name": "Construction Safety Assistant",
            "description": "Helps staff with safety procedures",
            "department": "safety",
            "instructions": "Assist employees with safety-related questions.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    assert response.status_code == 201, response.text


def test_same_org_read_skill():
    create_response = client.post(
        "/skills",
        json={
            "name": "Site Quality Monitor",
            "description": "Tracks quality checks",
            "department": "operations",
            "instructions": "Monitor site quality checks.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    skill_id = create_response.json()["id"]
    response = client.get(f"/skills/{skill_id}", headers=make_headers("abc-owner"))
    assert response.status_code == 200, response.text
    assert response.json()["id"] == skill_id


def test_cross_org_read_forbidden():
    create_response = client.post(
        "/skills",
        json={
            "name": "XYZ Only Skill",
            "description": "Should not be accessible by ABC",
            "department": "finance",
            "instructions": "This belongs to XYZ.",
            "requested_tools": [],
        },
        headers=make_headers("xyz-owner"),
    )
    skill_id = create_response.json()["id"]
    response = client.get(f"/skills/{skill_id}", headers=make_headers("abc-owner"))
    assert response.status_code in {403, 404}, response.text


def test_non_owner_activation_forbidden():
    create_response = client.post(
        "/skills",
        json={
            "name": "Member Activation Test",
            "description": "This must not activate by member",
            "department": "safety",
            "instructions": "Review this skill.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    skill_id = create_response.json()["id"]
    client.post(f"/skills/{skill_id}/review", headers=make_headers("abc-owner"))
    version_response = client.post(
        f"/skills/{skill_id}/versions",
        json={"instructions": "approved version", "requested_tools": []},
        headers=make_headers("abc-owner"),
    )
    version_id = version_response.json()["id"]
    response = client.post(
        f"/skills/{skill_id}/versions/{version_id}/activate",
        headers=make_headers("abc-member"),
    )
    assert response.status_code == 403, response.text


def test_owner_activation_succeeds():
    create_response = client.post(
        "/skills",
        json={
            "name": "Owner Activation Success",
            "description": "Owned by ABC",
            "department": "safety",
            "instructions": "Activate this skill.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    skill_id = create_response.json()["id"]
    client.post(f"/skills/{skill_id}/review", headers=make_headers("abc-owner"))
    version_response = client.post(
        f"/skills/{skill_id}/versions",
        json={"instructions": "new approved version", "requested_tools": []},
        headers=make_headers("abc-owner"),
    )
    version_id = version_response.json()["id"]
    response = client.post(
        f"/skills/{skill_id}/versions/{version_id}/activate",
        headers=make_headers("abc-owner"),
    )
    assert response.status_code == 200, response.text
    assert response.json()["skill_id"] == skill_id


def test_invalid_requested_tool_rejected():
    response = client.post(
        "/skills",
        json={
            "name": "Bad Tool Skill",
            "description": "Must reject invalid tools",
            "department": "operations",
            "instructions": "Use a valid tool.",
            "requested_tools": ["drop_database"],
        },
        headers=make_headers("abc-owner"),
    )
    assert response.status_code in {400, 422}, response.text


def test_disabled_skill_excluded_from_runtime():
    create_response = client.post(
        "/skills",
        json={
            "name": "Disable Me",
            "description": "Will be disabled",
            "department": "safety",
            "instructions": "This becomes active then disabled.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    skill_id = create_response.json()["id"]
    client.post(f"/skills/{skill_id}/review", headers=make_headers("abc-owner"))
    version_response = client.post(
        f"/skills/{skill_id}/versions",
        json={"instructions": "ready to activate", "requested_tools": []},
        headers=make_headers("abc-owner"),
    )
    version_id = version_response.json()["id"]
    client.post(f"/skills/{skill_id}/versions/{version_id}/activate", headers=make_headers("abc-owner"))
    disable_response = client.post(f"/skills/{skill_id}/disable", headers=make_headers("abc-owner"))
    assert disable_response.status_code == 200, disable_response.text
    runtime_response = client.get("/runtime/skills/safety", headers=make_headers("abc-owner"))
    assert runtime_response.status_code == 200, runtime_response.text
    names = [item["name"] for item in runtime_response.json()]
    assert "Disable Me" not in names


def test_audit_log_created_for_activation():
    create_response = client.post(
        "/skills",
        json={
            "name": "Audit Trace Skill",
            "description": "To check audit logging",
            "department": "finance",
            "instructions": "Audit me.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    skill_id = create_response.json()["id"]
    client.post(f"/skills/{skill_id}/review", headers=make_headers("abc-owner"))
    version_response = client.post(
        f"/skills/{skill_id}/versions",
        json={"instructions": "activate for audit", "requested_tools": []},
        headers=make_headers("abc-owner"),
    )
    version_id = version_response.json()["id"]
    client.post(f"/skills/{skill_id}/versions/{version_id}/activate", headers=make_headers("abc-owner"))
    audit_response = client.get("/audit", headers=make_headers("abc-owner"))
    assert audit_response.status_code == 200, audit_response.text
    assert any(item["event_type"] == "VERSION_ACTIVATED" for item in audit_response.json())


def test_duplicate_activation_is_idempotent():
    create_response = client.post(
        "/skills",
        json={
            "name": "Duplicate Activation Skill",
            "description": "Safe to activate twice",
            "department": "operations",
            "instructions": "Activate twice.",
            "requested_tools": [],
        },
        headers=make_headers("abc-owner"),
    )
    skill_id = create_response.json()["id"]
    client.post(f"/skills/{skill_id}/review", headers=make_headers("abc-owner"))
    version_response = client.post(
        f"/skills/{skill_id}/versions",
        json={"instructions": "duplicate activation", "requested_tools": []},
        headers=make_headers("abc-owner"),
    )
    version_id = version_response.json()["id"]
    first = client.post(f"/skills/{skill_id}/versions/{version_id}/activate", headers=make_headers("abc-owner"))
    second = client.post(f"/skills/{skill_id}/versions/{version_id}/activate", headers=make_headers("abc-owner"))
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["skill_id"] == skill_id
    assert second.json()["skill_id"] == skill_id


def test_runtime_returns_only_active_organization_skills():
    response = client.get("/runtime/skills/safety", headers=make_headers("abc-owner"))
    assert response.status_code == 200, response.text
    assert all(item["organization_id"] == "abc" for item in response.json())
