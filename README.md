# 🎬 Movie Recommendation System

**[Try the live movie recommender](https://movierecommendationsystem-kkrbgrfrn5jounwytpbhtm.streamlit.app/)**

A content-based movie recommendation web app built with **Python**, **Machine Learning (NLP)**, and **Streamlit**. Unlike traditional setups that split the backend (FastAPI/Render) and frontend, this project combines both into a single, easy-to-deploy **Streamlit** app.

## 🧰 Tech Stack

* **App & Deployment:** Streamlit
* **Machine Learning & NLP:** Python, Pandas, Scikit-Learn, NLTK
* **Movie Data & Posters:** TMDB (The Movie Database) API

## ⚙️ How It Works (Step-by-Step)

### Part 1: Building the Model (Offline)

1. **Clean the Data:** Loaded ~45,000 movies from the TMDB dataset, removed duplicates, and kept key info (`title`, `overview`, `genres`, `tagline`).
2. **Create Tags:** Combined each movie's overview, genres, and tagline into one text block (`tags`), then removed common stopwords and punctuation.
3. **Convert Text to Numbers:** Used **TF-IDF Vectorizer** to turn the text tags into numerical vectors so the model can compare them.
4. **Save Files:** Saved the processed movie list and TF-IDF matrices as `.pkl` (Pickle) files for instant loading later.

### Part 2: Running the App (Inside Streamlit)

1. **Load Model:** When the Streamlit app starts, it loads the saved `.pkl` files directly into memory (no separate backend server needed).
2. **Search or Browse:** Users can browse categories (*Trending*, *Popular*, *Top Rated*) or search for any movie.
3. **Find Similar Movies:** When a user clicks a movie, the app uses **Cosine Similarity** to compare its vector against all other movies and picks the closest matches.
4. **Fetch Posters & Details:** The app calls the **TMDB API** to get live movie posters, ratings, and backdrops, and displays them on screen.