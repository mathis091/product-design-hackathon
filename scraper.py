import json
import re
import sqlite3
from html import unescape
from pathlib import Path

import feedparser

THEMES = {
    "energie": ["énergie", "électricité", "isolation", "chauffage", "solaire", "photovolta", "pompe à chaleur", "kwh"],
    "dechets": ["déchet", "recycl", "compost", "tri", "plastique", "réemploi", "réutilis"],
    "mobilite": ["vélo", "transport", "mobilité", "covoitur", "voiture", "train", "trajet", "électrique"],
    "eau": ["eau", "économiser l'eau", "fuite", "douche", "arrosage"],
    "numerique": ["numérique", "green it", "sobriété", "data", "serveur", "cloud", "éco-conception"],
    "climat": ["climat", "carbone", "co2", "émission", "décarbon", "gaz à effet de serre"]
}

ACTION_WORDS = [
    "comment", "guide", "astuce", "solution", "réduire", "diminuer", "économiser", "optimiser",
    "remplacer", "éviter", "réparer", "réutiliser", "installer", "mettre en place", "plan d'action"
]

NEGATIVE_HINTS = [
    "opinion", "tribune", "éditorial", "polémique", "buzz", "people"
]

MIN_TEXT_LEN = 80 


def strip_html(text: str) -> str:
    if not text:
        return ""
    text = unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def normalize(text: str) -> str:
    return strip_html(text).lower()

def extract_tags(text: str):
    tags = []
    t = normalize(text)
    for theme, kws in THEMES.items():
        if any(kw.lower() in t for kw in kws):
            tags.append(theme)
    return tags

def determine_category(text: str) -> str:
    t = normalize(text)
    theme_counts = {}
    
    for theme, kws in THEMES.items():
        count = sum(1 for kw in kws if kw.lower() in t)
        if count > 0:
            theme_counts[theme] = count
    
    if not theme_counts:
        return "general"
    
    return max(theme_counts, key=theme_counts.get)

def score_item(title: str, summary: str) -> int:
    txt = normalize(f"{title} {summary}")

    if len(txt) < MIN_TEXT_LEN:
        return -999

    score = 0

    theme_hits = 0
    for kws in THEMES.values():
        if any(kw.lower() in txt for kw in kws):
            theme_hits += 1
    score += min(theme_hits, 3) * 2  # max +6

    if any(w in txt for w in ACTION_WORDS):
        score += 3


    # if any(n in txt for n in NEGATIVE_HINTS):
    #     score -= 3

    return score

def load_sources(path="sources.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def init_db(db_path="ideas.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            source TEXT NOT NULL,
            published TEXT,
            summary TEXT,
            tags TEXT,
            category TEXT,
            score INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    return conn


def insert_item(conn, item):
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO ideas (title, url, source, published, summary, tags, category, score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item["title"],
            item["url"],
            item["source"],
            item["published"],
            item["summary"],
            json.dumps(item["tags"]),
            item["category"],
            item["score"]
        ))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        # si l'url de larticle existe deja
        return False


def scrape():
    sources = load_sources()
    results = []

    for src in sources:
        feed = feedparser.parse(src["rss"])
        for e in feed.entries:
            title = strip_html(e.get("title", "").strip())
            link = e.get("link", "").strip()
            date = e.get("published", "") or e.get("updated", "")
            summary = strip_html(e.get("summary", "") or e.get("description", ""))

            s = score_item(title, summary)
            if s < 3:
                continue

            full_text = title + " " + summary
            item = {
                "title": title,
                "url": link,
                "source": src["name"],
                "published": date,
                "summary": summary[:350],
                "tags": extract_tags(full_text),
                "category": determine_category(full_text),
                "score": s
            }
            results.append(item)

    results.sort(key=lambda x: x["score"], reverse=True)
    return results


if __name__ == "__main__":
    # init la db
    conn = init_db("ideas.db")
    
    # scrape
    ideas = scrape()
    
    # inserer dans la db
    inserted = 0
    skipped = 0
    for item in ideas:
        if insert_item(conn, item):
            inserted += 1
        else:
            skipped += 1
    
    conn.close()
    
    print(f"✅ Scraping terminé:")
    print(f"  - {inserted} nouvelles idées ajoutées")
    print(f"  - {skipped} doublons ignorés")
    print(f"  - Total: {len(ideas)} idées retenues")
    print(f"  - Base de données: ideas.db")