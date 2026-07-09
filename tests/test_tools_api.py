from fastapi.testclient import TestClient

from backend.api.app import create_app


def test_tools_api_lists_builtin_tools() -> None:
    client = TestClient(create_app())

    response = client.get("/api/tools")

    assert response.status_code == 200
    names = {tool["name"] for tool in response.json()["tools"]}
    assert {
        "filesystem",
        "git",
        "terminal",
        "python",
        "browser",
        "document",
        "notification",
    } <= names


def test_tools_api_denies_unapproved_terminal_execution() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/tools/execute",
        json={"tool": "terminal", "input": {"command": "echo hello"}, "approved": False},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "denied"
