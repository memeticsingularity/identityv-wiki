from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["characters"] >= 90
    assert body["chapters"] >= 10


def test_characters_and_filters():
    response = client.get("/api/characters?faction=survivor&role=牵制型")
    assert response.status_code == 200
    rows = response.json()
    assert rows
    assert all(item["faction"] == "survivor" for item in rows)
    assert any("牵制型" in item["roles"] for item in rows)


def test_character_detail_has_relations():
    response = client.get("/api/characters/yuan-ding")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "园丁"
    assert body["portrait"].endswith(".webp")
    assert body["relations"]
    assert body["chapters"]
    assert len(body["skins"]) >= 40
    assert len(body["accessories"]) >= 10
    assert any(trait.get("description") for trait in body["traits"])


def test_story_and_navigation():
    response = client.get("/api/stories")
    assert response.status_code == 200
    arcs = response.json()
    assert len(arcs) >= 5
    assert sum(len(arc["chapters"]) for arc in arcs) >= 20
    chapter_slug = arcs[0]["chapters"][0]["slug"]
    chapter = client.get(f"/api/stories/{chapter_slug}")
    assert chapter.status_code == 200
    assert chapter.json()["beats"]
    assert chapter.json()["next"]

    latest = client.get("/api/stories/yesterday-cage-04")
    assert latest.status_code == 200
    assert latest.json()["analysis"]["counterpoints"]


def test_insights_have_counterpoints():
    response = client.get("/api/insights")
    assert response.status_code == 200
    insights = response.json()
    assert len(insights) >= 8
    detail = client.get(f"/api/insights/{insights[0]['slug']}")
    assert detail.status_code == 200
    assert detail.json()["counterpoints"]


def test_graph_and_search():
    graph = client.get("/api/graph?faction=survivor")
    assert graph.status_code == 200
    assert graph.json()["nodes"]
    result = client.get("/api/search?q=园丁")
    assert result.status_code == 200
    assert any(hit["type"] == "character" for hit in result.json()["hits"])
