"""Movie data and recommendations, called directly by the Streamlit UI."""
import os
import pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", encoding="utf-8-sig")
IMAGE = "https://image.tmdb.org/t/p/w500"


class MovieError(Exception):
    """An error that can be shown without exposing the API key."""


def api_key():
    key = os.getenv("TMDB_API_KEY", "").strip()
    if not key:
        try:
            key = str(st.secrets.get("TMDB_API_KEY", "")).strip()
        except (FileNotFoundError, KeyError):
            pass
    if not key:
        raise MovieError("Set TMDB_API_KEY in Streamlit Secrets or your local .env file.")
    return key


def get(path, **params):
    try:
        response = requests.get(
            "https://api.themoviedb.org/3" + path,
            params={"api_key": api_key(), "language": "en-US", **params},
            timeout=(4, 12),
        )
        if response.status_code == 401:
            raise MovieError("Check your TMDB v3 API key in Secrets.")
        if response.status_code == 429:
            raise MovieError("TMDB is busy. Try again in a minute.")
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        raise MovieError("Could not load data from TMDB. Please retry.") from None


def image(path):
    return IMAGE + path if path else None


def card(movie):
    return dict(tmdb_id=movie["id"], title=movie.get("title") or "Untitled",
                poster_url=image(movie.get("poster_path")),
                release_date=movie.get("release_date"))


@st.cache_data(ttl=900, max_entries=10)
def home(category):
    path = "/trending/movie/day" if category == "trending" else "/movie/" + category
    return [card(m) for m in get(path)["results"]]


@st.cache_data(ttl=300, max_entries=256)
def search(query):
    return [card(m) for m in get("/search/movie", query=query, include_adult="false")["results"]]


@st.cache_data(ttl=1800, max_entries=256)
def details(movie_id):
    movie = get(f"/movie/{int(movie_id)}")
    return dict(card(movie), overview=movie.get("overview"), genres=movie.get("genres") or [],
                backdrop_url=image(movie.get("backdrop_path")))


@st.cache_data(ttl=900, max_entries=128)
def genre_movies(genre_id, movie_id):
    data = get("/discover/movie", with_genres=genre_id, sort_by="popularity.desc")
    return [card(m) for m in data["results"] if m["id"] != movie_id][:12]


@st.cache_resource
def model():
    # Only load trusted project artifacts. No user-uploaded pickle files.
    def read(name):
        with (ROOT / name).open("rb") as handle:
            return pickle.load(handle)

    titles = read("df.pkl")["title"].astype(str).tolist()
    index = {str(k).strip().casefold(): int(v) for k, v in read("indices.pkl").items()}
    matrix = read("tfidf_matrix.pkl")
    if len(titles) != matrix.shape[0] or not all(0 <= i < len(titles) for i in index.values()):
        raise MovieError("The model files do not match. Use files from the same training run.")
    return titles, index, matrix


def similar_titles(title, limit=12):
    try:
        titles, index, matrix = model()
    except FileNotFoundError:
        raise MovieError("Check that df.pkl, indices.pkl and tfidf_matrix.pkl are next to app.py.") from None
    except (ImportError, ValueError, AttributeError, KeyError, EOFError, pickle.UnpicklingError):
        raise MovieError("Could not read the model. Check the pickle files and package versions.") from None
    key = title.strip().casefold()
    row = index.get(key)
    if row is None:
        return []
    # The saved TF-IDF rows are L2 normalized, so dot products give cosine similarity.
    scores = (matrix @ matrix[row].T).toarray().ravel()
    seen = {key}
    result = []
    for i in np.argsort(-scores):
        if scores[i] <= 0:
            break
        name = titles[i].strip()
        if name and name.casefold() not in seen:
            result.append(name)
            seen.add(name.casefold())
            if len(result) == limit:
                break
    return result


@st.cache_data(ttl=900, max_entries=128)
def similar_movies(title, movie_id):
    titles = similar_titles(title)
    if not titles:
        return [], []

    api_key()  # Initialize secrets in the Streamlit thread.
    def find(name):
        try:
            hits = get("/search/movie", query=name, include_adult="false")["results"]
        except MovieError:
            return None
        if not hits:
            return None
        return card(next((m for m in hits if (m.get("title") or "").casefold() == name.casefold()), hits[0]))

    cards, missing = [], []
    seen = {movie_id}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, match in zip(titles, pool.map(find, titles)):
            if match is None:
                missing.append(name)
            elif match["tmdb_id"] not in seen:
                cards.append(match)
                seen.add(match["tmdb_id"])
    return cards, missing
