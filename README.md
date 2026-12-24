# IPL Myth Buster

**Does winning the toss really help you win?**

I analysed **1,243 IPL matches (2008–2026)** using SQL and Python to test five famous IPL myths.

## Skills used — from my 4 IBM certificates

| IBM Certificate | How it is used in this project |
|---|---|
| SQL and Relational Databases 101 | SQLite database (`data/ipl.db`) with `matches` and `team_summary` tables; 7 SQL queries in `queries.sql` |
| Python for Data Science | Python code in `main.py` to load and clean match data |
| Data Analysis with Python | Pandas calculations for every myth percentage |
| Data Visualization with Python | Matplotlib charts and a 7-slide LinkedIn carousel |

## Results

| Myth | Result | Verdict |
|---|---:|---|
| Toss winner wins the match | 51.6% | Mostly a myth — close to a coin flip |
| Chasing team wins | 54.4% | Slightly true |
| Choosing to field after toss wins | 54.7% | Fielding first helps |
| Choosing to bat after toss wins | 45.3% | Batting first is harder |
| Scoring 200+ batting first wins | 75.9% (212 matches) | Mostly true, not guaranteed |
| Player of the Match from winning team | 97.6% | Almost always true |
| Most match wins | Mumbai Indians — 155 | — |
| Average first-innings score | 161.9 (2008) → 195.7 (2026) | IPL scoring keeps rising |

Percentages use 1,218 decided matches. Chasing and 200+ analysis excludes rain-shortened (D/L) matches.

## How to run

```bash
pip install -r requirements.txt
python main.py
```

The script downloads IPL data from Cricsheet if needed, builds the SQLite database, runs the SQL queries, calculates the results, and creates all charts.

## Project files

- `main.py` — complete Python project
- `queries.sql` — 7 SQL queries
- `data/matches.csv` — cleaned match data (1,243 matches)
- `data/ipl.db` — SQLite database
- `output/IPL-Myth-Buster-LinkedIn-Carousel.pdf` — ready-to-post LinkedIn carousel
- `output/IPL-Myth-Buster-Data.xlsx` — matches and results in Excel
- `output/charts/` — all chart images
- `output/sql_results.txt` — SQL query answers
- `LINKEDIN_POST.md` — ready LinkedIn caption

## Data source

Cricsheet open ball-by-ball data: https://cricsheet.org/downloads/ipl_json.zip
