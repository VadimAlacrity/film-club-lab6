import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path as ApiPath
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

ROOT = Path(__file__).resolve().parent
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
app = FastAPI(title="Голосование за фильм в киноклубе", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://vadimalacrity.github.io", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class FilmInput(BaseModel):
    title: Text


class FilmResult(BaseModel):
    id: int
    title: str
    votes: int


class VoteInput(BaseModel):
    voter: Text


class ErrorResponse(BaseModel):
    detail: str


@contextmanager
def database():
    path = Path(os.environ.get("CLUB_DB", str(ROOT / "data" / "club.db")))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS films (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                title_key TEXT UNIQUE NOT NULL
            );
            CREATE TABLE IF NOT EXISTS votes (
                voter_key TEXT PRIMARY KEY NOT NULL,
                film_id INTEGER NOT NULL REFERENCES films(id)
            );
        """)
        with connection:
            yield connection
    finally:
        connection.close()


@app.get("/health", tags=["Служебное"], summary="Проверить доступность сервера")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/films", tags=["Фильмы"], summary="Получить фильмы и число голосов")
def films() -> list[FilmResult]:
    with database() as connection:
        records = connection.execute("""
            SELECT films.id, films.title, COUNT(votes.film_id) AS votes
            FROM films LEFT JOIN votes ON votes.film_id = films.id
            GROUP BY films.id
            ORDER BY votes DESC, films.id
        """).fetchall()
    return [FilmResult(**dict(record)) for record in records]


@app.post(
    "/api/films", tags=["Фильмы"], summary="Предложить фильм", status_code=201,
    responses={409: {"model": ErrorResponse, "description": "Такой фильм уже есть"}},
)
def add_film(film: FilmInput) -> FilmResult:
    with database() as connection:
        result = connection.execute(
            "INSERT INTO films (title, title_key) VALUES (?, ?) ON CONFLICT(title_key) DO NOTHING",
            (film.title, film.title.casefold()),
        )
        if result.rowcount == 0:
            raise HTTPException(409, "Фильм с таким названием уже есть.")
        return FilmResult(id=result.lastrowid, title=film.title, votes=0)


@app.post(
    "/api/films/{film_id}/votes", tags=["Голосование"], summary="Отдать голос", status_code=204,
    responses={
        404: {"model": ErrorResponse, "description": "Фильм не найден"},
        409: {"model": ErrorResponse, "description": "Имя участника уже использовано"},
    },
)
def vote(film_id: Annotated[int, ApiPath(gt=0)], ballot: VoteInput) -> None:
    with database() as connection:
        result = connection.execute("""
            INSERT INTO votes (voter_key, film_id)
            SELECT ?, id FROM films WHERE id = ?
            ON CONFLICT(voter_key) DO NOTHING
        """, (ballot.voter.casefold(), film_id))
        if result.rowcount == 0:
            if connection.execute("SELECT id FROM films WHERE id = ?", (film_id,)).fetchone() is None:
                raise HTTPException(404, "Фильм не найден.")
            raise HTTPException(409, "Участник с таким именем уже голосовал.")


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
