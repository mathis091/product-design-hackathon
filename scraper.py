import json
import re
import sqlite3
from html import unescape
from pathlib import Path
import feedparser
from dateutil import parser
import datetime

# --- CONFIGURATION ---
DB_NAME = "ideas.db"
SOURCES_FILE = "sources.json"

THEMES = {
    "energie": ["énergie", "électricité", "isolation", "chauffage", "solaire", "photovolta", "pompe à chaleur", "kwh", "nucléaire", "éolien"],
    "dechets": ["déchet", "recycl", "compost", "tri", "plastique", "réemploi", "réutilis", "consiel", "gaspillage"],
    "mobilite": ["vélo", "transport", "mobilité", "covoitur", "voiture", "train", "trajet", "électrique", "sncf", "avion"],
    "eau": ["eau", "économiser l'eau", "fuite", "douche", "arrosage", "sécheresse", "nappe", "rivière"],
    "numerique": ["numérique", "green it", "sobriété", "data", "serveur", "cloud", "éco-conception", "5g", "ia"],
    "climat": ["climat", "carbone", "co2", "émission", "décarbon", "gaz à effet de serre", "réchauffement", "giec"],
    "biodiversite": ["bio", "faune", "flore", "nature", "forêt", "arbre", "animal", "insecte", "agriculture"]
}

ACTION_WORDS = [
    "comment", "guide", "astuce", "solution", "réduire", "diminuer", "économiser", "optimiser",
    "remplacer", "éviter", "réparer", "réutiliser", "installer", "mettre en place", "plan d'action",
    "comprendre", "découvrir", "agir"
]

MIN_TEXT_LEN = 80 

def strip_html(text: str) -> str:
    if not text: return ""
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
    # Dédoublonnage des tags
    return list(set(tags))

def determine_category(text: str) -> str:
    t = normalize(text)
    theme_counts = {}
    for theme, kws in THEMES.items():
        count = sum(1 for kw in kws if kw.lower() in t)
        if count > 0:
            theme_counts[theme] = count
    
    if not theme_counts:
        return "Général"
    
    # On prend la catégorie la plus présente
    best_cat = max(theme_counts, key=theme_counts.get)
    return best_cat.capitalize()

def score_item(title: str, summary: str) -> int:
    txt = normalize(f"{title} {summary}")

    if len(txt) < MIN_TEXT_LEN:
        return -999

    score = 0
    # Bonus par mot clé thématique trouvé
    theme_hits = 0
    for kws in THEMES.values():
        if any(kw.lower() in txt for kw in kws):
            theme_hits += 1
    score += min(theme_hits, 4) * 2

    # Gros bonus si c'est "actionnable"
    if any(w in txt for w in ACTION_WORDS):
        score += 4

    return score

def load_sources(path=SOURCES_FILE):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"⚠️ Fichier {path} introuvable. Création d'un fichier exemple.")
        exemple = [{"name": "ADEME Presse", "rss": "https://presse.ademe.fr/feed"}]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(exemple, f)
        return exemple

def init_db(db_path=DB_NAME):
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
        # Doublon (URL déjà en base) -> On ignore
        return False

def scrape():
    sources = load_sources()
    results = []

    print("📡 Début de la collecte RSS...")
    for src in sources:
        try:
            print(f"   - Lecture de {src['name']}...")
            feed = feedparser.parse(src["rss"])
            
            for e in feed.entries:
                title = strip_html(e.get("title", "").strip())
                link = e.get("link", "").strip()
                
                # Gestion de la date (pour avoir un format propre pour le tri)
                raw_date = e.get("published", "") or e.get("updated", "")
                try:
                    # On essaie de convertir en format ISO standard pour que le tri SQL marche bien
                    dt = parser.parse(raw_date)
                    clean_date = dt.isoformat()
                except:
                    clean_date = raw_date

                summary = strip_html(e.get("summary", "") or e.get("description", ""))

                # Scoring
                s = score_item(title, summary)
                if s < 2: # Seuil de qualité (si < 2, c'est sûrement du bruit)
                    continue

                full_text = title + " " + summary
                item = {
                    "title": title,
                    "url": link,
                    "source": src["name"],
                    "published": clean_date, # On sauvegarde la date propre
                    "summary": summary[:400] + "..." if len(summary) > 400 else summary,
                    "tags": extract_tags(full_text),
                    "category": determine_category(full_text),
                    "score": s
                }
                results.append(item)
        except Exception as e:
            print(f"❌ Erreur sur {src['name']}: {e}")

    # On trie les résultats par score avant insertion
    results.sort(key=lambda x: x["score"], reverse=True)
    return results

# --- FONCTION APPELÉE PAR LE SITE WEB (Bouton Refresh) ---
def run_global_scrape():
    conn = init_db()
    ideas = scrape()
    
    inserted = 0
    for item in ideas:
        if insert_item(conn, item):
            inserted += 1
    
    conn.close()
    print(f"✨ Cycle terminé : {inserted} nouveaux articles ajoutés.")
    return inserted

# --- FONCTION POUR LE LANCEMENT MANUEL EN CONSOLE ---
if __name__ == "__main__":
    count = run_global_scrape()