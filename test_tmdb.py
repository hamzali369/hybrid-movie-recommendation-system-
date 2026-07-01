import sqlite3
import requests

API_KEY = "3fca7e4cef11bb268d9bc32421b547cc"

# Check DB IDs
conn = sqlite3.connect('cinesoul.db')
c = conn.cursor()
c.execute("SELECT id, title FROM movies LIMIT 5")
movies = c.fetchall()
conn.close()

print("Movies in DB:", movies)

for movie_id, title in movies:
    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={API_KEY}"
    resp = requests.get(url)
    print(f"Movie {title} (ID {movie_id}): Status {resp.status_code}")
    if resp.status_code == 200:
        print("  Trailer URL check:", f"https://api.themoviedb.org/3/movie/{movie_id}/videos?api_key={API_KEY}")
        v_resp = requests.get(f"https://api.themoviedb.org/3/movie/{movie_id}/videos?api_key={API_KEY}")
        print("  Videos count:", len(v_resp.json().get('results', [])))
