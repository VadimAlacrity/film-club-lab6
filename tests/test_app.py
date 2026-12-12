import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CLUB_DB", str(tmp_path / "test.db"))
    with TestClient(app) as browser:
        yield browser


def add_film(client, title):
    response = client.post("/api/films", json={"title": title})
    assert response.status_code == 201
    return response.json()["id"]


def test_home_and_health(client):
    assert "Киноклуб" in client.get("/").text
    assert client.get("/health").json() == {"status": "ok"}


def test_add_film_and_normalize_title(client):
    assert client.get("/api/films").json() == []
    film_id = add_film(client, "  Интерстеллар  ")
    assert client.get("/api/films").json() == [
        {"id": film_id, "title": "Интерстеллар", "votes": 0}
    ]
    assert client.post("/api/films", json={"title": "интерстеллар"}).status_code == 409


def test_vote_and_rank_films(client):
    first = add_film(client, "Прибытие")
    second = add_film(client, "Дюна")
    url = f"/api/films/{second}/votes"
    assert client.post(url, json={"voter": "Анна"}).status_code == 204
    assert client.post(url, json={"voter": "Борис"}).status_code == 204
    response = client.get("/api/films").json()
    assert [(film["id"], film["votes"]) for film in response] == [(second, 2), (first, 0)]


def test_duplicate_vote_does_not_change_results(client):
    first = add_film(client, "Дюна")
    second = add_film(client, "Прибытие")
    assert client.post(f"/api/films/{first}/votes", json={"voter": "Анна"}).status_code == 204
    assert client.post(f"/api/films/{second}/votes", json={"voter": " анна "}).status_code == 409
    assert [film["votes"] for film in client.get("/api/films").json()] == [1, 0]


def test_unknown_film_does_not_use_up_vote(client):
    assert client.post("/api/films/999/votes", json={"voter": "Анна"}).status_code == 404
    film_id = add_film(client, "Дюна")
    assert client.post(f"/api/films/{film_id}/votes", json={"voter": "Анна"}).status_code == 204


@pytest.mark.parametrize("value", ["", "   ", "a" * 121])
def test_invalid_input(client, value):
    assert client.post("/api/films", json={"title": value}).status_code == 422
    assert client.post("/api/films/1/votes", json={"voter": value}).status_code == 422
