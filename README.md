<div align="center">

# Shifters Watch

**One dashboard for environmental and energy-transition news, pulled from trusted RSS feeds, sorted by theme and searchable in a few clicks.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white)
![Epitech](https://img.shields.io/badge/Epitech-Product%20Design%20Hackathon-0f172a)

![Shifters Watch dashboard](docs/assets/dashboard.png)

</div>

---

## Overview

Following the ecological transition means checking many websites: public agencies, international organizations and the press. **Shifters Watch** is a news-monitoring tool built during a product design hackathon to fix that. It:

1. **collects** articles from a curated list of RSS/Atom feeds (ADEME, UNEP, the French climate-adaptation portal, Wikinews, Google News),
2. **filters and scores** them by keyword so that only relevant, action-oriented content is kept,
3. **categorizes and tags** each article by theme (energy, waste, mobility, water, digital, climate, biodiversity),
4. **displays** them in a dark, card-based dashboard with search, filters, sorting and pagination.

The interface is in French, since the target audience and most sources are French-speaking.

## Features

- **Multi-source aggregation**: 10 RSS/Atom feeds configured in [`sources.json`](sources.json), easy to extend.
- **Relevance scoring**: each entry gets a score based on how many themes it covers and whether it contains "action" words (*guide, réduire, économiser, solution*...). Entries that are too short or score below the threshold are discarded.
- **Automatic categorization**: the theme with the most keyword hits becomes the article's category (`Général` if none match); every matching theme is also stored as a tag.
- **Deduplication**: article URLs are unique in the database, so re-scraping never creates duplicates.
- **One-click refresh**: the **ACTUALISER** button triggers a new scrape and shows how many articles were added.
- **Search and filters**: full-text search in titles and summaries, filter by category and by source, sort by most recent or oldest.
- **French date formatting**: dates from every feed are normalized and shown as e.g. *Jeudi 22 janvier 2026*.
- **Pagination**: 9 articles per page.
- **Responsive grid**: 1, 2 or 3 columns depending on screen width.

## Screenshots

| Dashboard (latest news) | Search + category filter |
| :---: | :---: |
| ![Dashboard](docs/assets/dashboard.png) | ![Search "recyclage" in the Déchets category](docs/assets/search-filter.png) |

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python, [Flask](https://flask.palletsprojects.com/) (routing, Jinja2 templates, flash messages) |
| Scraping | [feedparser](https://pypi.org/project/feedparser/) for RSS/Atom, [python-dateutil](https://pypi.org/project/python-dateutil/) for date parsing |
| Storage | SQLite (`ideas.db`, table `ideas`) |
| Frontend | HTML + Jinja2, [Tailwind CSS](https://tailwindcss.com/) loaded from its CDN |

## Project structure

```
product-design-hackathon/
├── app.py                  # Flask app: dashboard route, filters, pagination, /refresh
├── scraper.py              # RSS fetching, scoring, tagging, SQLite storage
├── sources.json            # List of RSS/Atom feeds (name + URL)
├── ideas.db                # SQLite database pre-filled with scraped articles
├── templates/
│   └── dashboard.html      # Single-page dashboard (Tailwind, dark theme)
├── user_journey.md         # User journey written for the product design part
└── docs/assets/            # README screenshots
```

### How it works

```
sources.json ──► scraper.py ──► score / tag / categorize ──► ideas.db ──► app.py ──► dashboard.html
                   ▲                                                         │
                   └──────────────────── GET /refresh ◄──────────────────────┘
```

The `ideas` table stores `title`, `url` (unique), `source`, `published`, `summary` (truncated to 400 characters), `tags` (JSON list), `category`, `score` and `created_at`.

## Getting started

### Prerequisites

- Python 3
- `pip`
- An internet connection (to fetch the feeds and to load Tailwind from its CDN)

### Installation

```bash
git clone https://github.com/mathis091/product-design-hackathon.git
cd product-design-hackathon

python -m venv venv
# Linux / macOS
source venv/bin/activate
# Windows
venv\Scripts\activate

pip install flask python-dateutil feedparser
```

### Run the dashboard

```bash
python app.py
```

Then open <http://127.0.0.1:5000>. The app runs with Flask's debug mode enabled, so use it for local development only.

The repository already ships with a populated `ideas.db`, so the dashboard works right away.

### Fetch the latest articles

Either click **ACTUALISER** in the dashboard, or run the scraper directly:

```bash
python scraper.py
```

It creates the `ideas` table if needed and inserts only articles that are not already stored.

## Usage

The dashboard is driven by query parameters, so any filtered view can be bookmarked or shared:

| Parameter | Example | Description |
| --- | --- | --- |
| `q` | `?q=recyclage` | Search in titles and summaries |
| `category` | `?category=Energie` | Filter by category |
| `source` | `?source=ADEME - Énergies` | Filter by feed name |
| `sort` | `?sort=asc` | `desc` (most recent, default) or `asc` (oldest) |
| `page` | `?page=2` | Page number |

Example: <http://127.0.0.1:5000/?q=recyclage&category=Dechets&sort=desc>

### Adding a source

Append an entry to [`sources.json`](sources.json), then refresh:

```json
{"name": "My source", "rss": "https://example.com/feed.xml"}
```

### Customizing themes

Themes, keywords and the "action" vocabulary are plain Python dictionaries/lists at the top of [`scraper.py`](scraper.py) (`THEMES`, `ACTION_WORDS`, `MIN_TEXT_LEN`).

## User journey

The product design side of the hackathon is documented in [`user_journey.md`](user_journey.md) (in French): arriving on the site, skimming articles, using filters, reading a source article, browsing over time, and refreshing to see new publications first.

## Team

- [KilianP34](https://github.com/KilianP34): Flask app, dashboard, scraper improvements and tags
- [mathis091](https://github.com/mathis091): initial scraper, feed list and database
- Nicolas: user journey

## Context

This project was built in January 2026 during the first-year **Product Design Hackathon** at **Epitech Montpellier** (Bachelor, promo 2028). It is a school project made in a short time frame, focused on the product idea and user experience rather than production readiness.
