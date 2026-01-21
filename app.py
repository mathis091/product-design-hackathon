from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import json
import math
from dateutil import parser
import re
import scraper

app = Flask(__name__)
app.secret_key = 'shifters_secret'

ARTICLES_PAR_PAGE = 9

# Dictionnaires de traduction
MOIS_FR_TO_EN = {
    'janvier': 'January', 'février': 'February', 'mars': 'March', 'avril': 'April',
    'mai': 'May', 'juin': 'June', 'juillet': 'July', 'août': 'August',
    'septembre': 'September', 'octobre': 'October', 'novembre': 'November', 'décembre': 'December',
    'janv.': 'January', 'févr.': 'February', 'avr.': 'April', 'juil.': 'July',
    'sept.': 'September', 'oct.': 'October', 'nov.': 'November', 'déc.': 'December'
}

JOURS_FR = {0: 'Lundi', 1: 'Mardi', 2: 'Mercredi', 3: 'Jeudi', 4: 'Vendredi', 5: 'Samedi', 6: 'Dimanche'}
MOIS_FR_OUTPUT = {1: 'janvier', 2: 'février', 3: 'mars', 4: 'avril', 5: 'mai', 6: 'juin', 7: 'juillet', 8: 'août', 9: 'septembre', 10: 'octobre', 11: 'novembre', 12: 'décembre'}

def get_db_connection():
    conn = sqlite3.connect('ideas.db')
    conn.row_factory = sqlite3.Row
    return conn


def parse_date(value):
    if not value: return None
    try:
        clean_val = value.lower()
        for fr, en in MOIS_FR_TO_EN.items():
            if fr in clean_val:
                clean_val = clean_val.replace(fr, en)
        return parser.parse(clean_val, fuzzy=True)
    except:
        return None

@app.template_filter('format_date_fr')
def format_date_fr(value):
    if not value: return ""
    try:
        dt = parse_date(value)
        if not dt: return value
        
        # 3. Reformatage en Français propre
        jour_nom = JOURS_FR[dt.weekday()]
        mois_nom = MOIS_FR_OUTPUT[dt.month]
        return f"{jour_nom} {dt.day} {mois_nom} {dt.year}"
    except:
        # Si vraiment c'est illisible, on renvoie tel quel
        return value

@app.route('/refresh')
def refresh_data():
    try:
        nouveaux = scraper.run_global_scrape()
        flash(f'Mise à jour réussie : {nouveaux} articles ajoutés.', 'success')
    except Exception as e:
        flash(f'Erreur : {str(e)}', 'error')
    return redirect(url_for('index'))

@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    query = request.args.get('q', '')
    filtre_source = request.args.get('source', '')
    filtre_category = request.args.get('category', '')
    sort_order = request.args.get('sort', 'desc')
    date_debut = request.args.get('date_debut', '')
    date_fin = request.args.get('date_fin', '')
    
    conn = get_db_connection()
    sql_base = "FROM ideas WHERE 1=1"
    params = []

    if query:
        sql_base += " AND (title LIKE ? OR summary LIKE ?)"
        params.extend([f'%{query}%', f'%{query}%'])
    if filtre_source:
        sql_base += " AND source = ?"
        params.append(filtre_source)
    if filtre_category:
        sql_base += " AND category = ?"
        params.append(filtre_category)
        
    # Filtre date simplifié (YYYY-MM-DD string compare)
    if date_debut:
        # On essaie de filtrer, mais comme la date stockée est brute, c'est approximatif
        # L'idéal serait de stocker en TIMESTAMP dans scraper.py
        pass 

    # On récupère TOUS les résultats pour trier en Python
    sql_final = f"SELECT * {sql_base}"
    articles_raw = conn.execute(sql_final, params).fetchall()
    sources = conn.execute("SELECT DISTINCT source FROM ideas").fetchall()
    categories = conn.execute("SELECT DISTINCT category FROM ideas").fetchall()
    conn.close()

    # Transformation en liste de dicts
    all_articles = []
    for row in articles_raw:
        item = dict(row)
        try: item['tags'] = json.loads(item['tags'])
        except: item['tags'] = []
        
        # Ajout d'un champ date parsé pour le tri
        dt = parse_date(item['published'])
        # Si pas de date, on met une date très vieille (an 1) pour qu'il soit à la fin (ou au début selon le tri)
        item['_sort_date'] = dt.timestamp() if dt else 0
        
        all_articles.append(item)

    # Tri Python
    reverse = (sort_order == 'desc')
    all_articles.sort(key=lambda x: x['_sort_date'], reverse=reverse)

    # Pagination manuelle (slicing)
    total_articles = len(all_articles)
    total_pages = math.ceil(total_articles / ARTICLES_PAR_PAGE)
    
    start = (page - 1) * ARTICLES_PAR_PAGE
    end = start + ARTICLES_PAR_PAGE
    articles = all_articles[start:end]
    
    return render_template('dashboard.html', articles=articles, sources=sources, categories=categories, query=query, page=page, total_pages=total_pages, date_debut=date_debut, date_fin=date_fin)

if __name__ == '__main__':
    app.run(debug=True)