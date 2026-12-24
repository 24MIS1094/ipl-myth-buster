"""
IPL Myth Buster
---------------
Skills used (from 4 IBM certificates):
1. SQL and Relational Databases 101  -> SQLite database + queries.sql
2. Python for Data Science           -> Python data loading and cleaning
3. Data Analysis with Python         -> Pandas analysis
4. Data Visualization with Python    -> Matplotlib LinkedIn carousel charts

Data source: Cricsheet IPL ball-by-ball JSON (open data)
https://cricsheet.org/downloads/ipl_json.zip
"""

import json
import sqlite3
import urllib.request
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

BASE = Path(__file__).resolve().parent
RAW_ZIP = BASE / "data" / "raw" / "ipl_json.zip"
MATCHES_CSV = BASE / "data" / "matches.csv"
DB_PATH = BASE / "data" / "ipl.db"
CHART_DIR = BASE / "output" / "charts"
OUTPUT_DIR = BASE / "output"

NAVY = "#0B1F4A"
ORANGE = "#FF7A1A"
TEAL = "#00B8A9"
LIGHT = "#F4F7FF"
GREY = "#8A94AD"
RED = "#EF476F"
GREEN = "#06D6A0"


def download_data():
    RAW_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if not RAW_ZIP.exists():
        print("Downloading IPL data from Cricsheet...")
        urllib.request.urlretrieve(
            "https://cricsheet.org/downloads/ipl_json.zip", RAW_ZIP
        )


def innings_total(innings):
    """Total runs and wickets in one innings."""
    runs = 0
    wickets = 0
    for over in innings.get("overs", []):
        for ball in over.get("deliveries", []):
            runs += ball.get("runs", {}).get("total", 0)
            wickets += len(ball.get("wickets", []))
    return runs, wickets


def load_matches():
    rows = []
    with zipfile.ZipFile(RAW_ZIP) as archive:
        names = [n for n in archive.namelist() if n.endswith(".json")]
        for name in names:
            data = json.loads(archive.read(name))
            info = data["info"]
            outcome = info.get("outcome", {})
            innings = data.get("innings", [])

            batting_first = innings[0]["team"] if len(innings) >= 1 else None
            batting_second = innings[1]["team"] if len(innings) >= 2 else None
            first_score, first_wickets = (
                innings_total(innings[0]) if len(innings) >= 1 else (None, None)
            )
            second_score, second_wickets = (
                innings_total(innings[1]) if len(innings) >= 2 else (None, None)
            )

            winner = outcome.get("winner") or outcome.get("eliminator")
            result_type = "normal" if outcome.get("winner") else outcome.get("result", "no result")

            # Which team did the Player of the Match play for?
            pom = (info.get("player_of_match") or [None])[0]
            pom_team = None
            for team, players in info.get("players", {}).items():
                if pom in players:
                    pom_team = team

            season = str(info.get("season", ""))
            season_year = int(season[:4]) + (1 if "/" in season else 0)

            rows.append({
                "match_id": Path(name).stem,
                "date": (info.get("dates") or [None])[0],
                "season": season,
                "season_year": season_year,
                "city": info.get("city"),
                "venue": info.get("venue"),
                "team1": info["teams"][0],
                "team2": info["teams"][1],
                "toss_winner": info.get("toss", {}).get("winner"),
                "toss_decision": info.get("toss", {}).get("decision"),
                "batting_first": batting_first,
                "batting_second": batting_second,
                "first_innings_score": first_score,
                "first_innings_wickets": first_wickets,
                "second_innings_score": second_score,
                "second_innings_wickets": second_wickets,
                "winner": winner,
                "result_type": result_type,
                "dl_applied": 1 if outcome.get("method") else 0,
                "win_by_runs": outcome.get("by", {}).get("runs"),
                "win_by_wickets": outcome.get("by", {}).get("wickets"),
                "player_of_match": pom,
                "player_of_match_team": pom_team,
            })

    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    # Simple, readable derived columns
    df["toss_winner_won"] = (df["toss_winner"] == df["winner"]).astype(int)
    df["chasing_team_won"] = (df["batting_second"] == df["winner"]).astype(int)
    df["batting_first_won"] = (df["batting_first"] == df["winner"]).astype(int)
    df["pom_from_winning_team"] = (
        df["player_of_match_team"] == df["winner"]
    ).astype(int)
    return df


def save_database(df):
    MATCHES_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(MATCHES_CSV, index=False)
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("matches", conn, if_exists="replace", index=False)
        # Team summary table (relational-database practice)
        teams = sorted(set(df["team1"]) | set(df["team2"]))
        team_rows = []
        for team in teams:
            played = int(((df["team1"] == team) | (df["team2"] == team)).sum())
            wins = int((df["winner"] == team).sum())
            toss_wins = int((df["toss_winner"] == team).sum())
            team_rows.append((team, played, wins, toss_wins,
                              round(100 * wins / played, 2) if played else 0))
        pd.DataFrame(
            team_rows,
            columns=["team", "matches_played", "wins", "toss_wins", "win_percentage"],
        ).to_sql("team_summary", conn, if_exists="replace", index=False)


def run_sql_queries():
    """Run every query in queries.sql and save the answers."""
    sql_text = (BASE / "queries.sql").read_text()
    queries = [q.strip() for q in sql_text.split(";") if q.strip()]
    lines = []
    with sqlite3.connect(DB_PATH) as conn:
        for i, query in enumerate(queries, start=1):
            result = pd.read_sql_query(query, conn)
            result.to_csv(OUTPUT_DIR / f"sql_result_{i}.csv", index=False)
            lines.append(f"\n--- Query {i} ---\n{query};\n\n{result.to_string(index=False)}\n")
    (OUTPUT_DIR / "sql_results.txt").write_text("\n".join(lines))


def pct(part, total):
    return round(100 * part / total, 1) if total else 0


def analyse(df):
    # Only normal, decided matches (no ties / no-results) for fair percentages
    decided = df[df["result_type"] == "normal"].copy()
    # Chasing/score myths: exclude rain-shortened (D/L) matches
    fair = decided[decided["dl_applied"] == 0].copy()
    score_200 = fair[fair["first_innings_score"] >= 200]
    pom = decided[decided["player_of_match_team"].notna()]

    results = {
        "total_matches": int(len(df)),
        "decided_matches": int(len(decided)),
        "seasons": f"{df['season_year'].min()}-{df['season_year'].max()}",
        "myth1_toss_winner_win_pct": pct(decided["toss_winner_won"].sum(), len(decided)),
        "myth2_chasing_win_pct": pct(fair["chasing_team_won"].sum(), len(fair)),
        "myth2_defending_win_pct": pct(fair["batting_first_won"].sum(), len(fair)),
        "myth3_choose_field_win_pct": pct(
            decided[decided["toss_decision"] == "field"]["toss_winner_won"].sum(),
            len(decided[decided["toss_decision"] == "field"]),
        ),
        "myth3_choose_bat_win_pct": pct(
            decided[decided["toss_decision"] == "bat"]["toss_winner_won"].sum(),
            len(decided[decided["toss_decision"] == "bat"]),
        ),
        "myth4_score_200_matches": int(len(score_200)),
        "myth4_score_200_win_pct": pct(score_200["batting_first_won"].sum(), len(score_200)),
        "myth5_pom_winning_team_pct": pct(pom["pom_from_winning_team"].sum(), len(pom)),
    }

    team_wins = decided["winner"].value_counts()
    results["most_wins_team"] = team_wins.index[0]
    results["most_wins"] = int(team_wins.iloc[0])

    season_scores = (
        fair.groupby("season_year")["first_innings_score"].mean().round(1)
    )
    results["avg_first_score_first_season"] = float(season_scores.iloc[0])
    results["avg_first_score_latest_season"] = float(season_scores.iloc[-1])

    pd.DataFrame([results]).T.rename(columns={0: "value"}).to_csv(
        OUTPUT_DIR / "results.csv"
    )
    (OUTPUT_DIR / "summary.json").write_text(json.dumps(results, indent=2))
    return results, season_scores


def slide(number, myth, question, labels, values, verdict, verdict_color, note, filename):
    """One LinkedIn carousel slide (portrait 4:5)."""
    fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
    fig.patch.set_facecolor(NAVY)
    ax.set_facecolor(NAVY)

    fig.text(0.07, 0.94, f"MYTH {number} / 5", color=ORANGE,
             fontsize=20, fontweight="bold")
    fig.text(0.07, 0.885, myth, color="white", fontsize=34,
             fontweight="bold", wrap=True)
    fig.text(0.07, 0.845, question, color=GREY, fontsize=19)

    colors = [ORANGE, TEAL, GREEN, RED][:len(labels)]
    bars = ax.barh(labels[::-1], values[::-1], color=colors[::-1],
                   height=0.52, edgecolor="none")
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], color=GREY, fontsize=15)
    ax.tick_params(axis="y", labelsize=19, colors="white", length=0)
    ax.tick_params(axis="x", colors=GREY)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis="x", color="white", alpha=0.12)
    ax.set_axisbelow(True)
    for bar, value in zip(bars, values[::-1]):
        ax.text(value + 1.5, bar.get_y() + bar.get_height() / 2,
                f"{value:.1f}%", va="center", color="white",
                fontsize=22, fontweight="bold")

    fig.text(0.07, 0.20, f"VERDICT: {verdict}", color=verdict_color,
             fontsize=30, fontweight="bold")
    fig.text(0.07, 0.145, note, color=LIGHT, fontsize=18, wrap=True,
             va="top")
    fig.text(0.07, 0.035, "IPL Myth Buster  •  SQL + Python  •  Data: Cricsheet",
             color=GREY, fontsize=14)
    plt.subplots_adjust(left=0.30, right=0.93, top=0.76, bottom=0.30)
    fig.savefig(CHART_DIR / filename, facecolor=NAVY)
    plt.close(fig)


def cover_slide(results):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
    fig.patch.set_facecolor(NAVY)
    fig.text(0.07, 0.90, "IPL MYTH BUSTER", color=ORANGE, fontsize=24,
             fontweight="bold")
    fig.text(0.07, 0.74, "Does winning\nthe toss really\nhelp you win?", color="white",
             fontsize=54, fontweight="bold", va="top", linespacing=1.15)
    fig.text(0.07, 0.42,
             f"I analysed {results['total_matches']:,} IPL matches\n"
             f"({results['seasons']}) using SQL & Python\n"
             "to test 5 famous IPL myths.",
             color=LIGHT, fontsize=24, va="top", linespacing=1.5)
    fig.text(0.07, 0.16, "Swipe to see the verdicts →", color=TEAL,
             fontsize=24, fontweight="bold")
    fig.text(0.07, 0.05, "Arjun  •  IBM Certified: SQL | Python | Data Analysis | Visualization",
             color=GREY, fontsize=15)
    fig.savefig(CHART_DIR / "00_cover.png", facecolor=NAVY)
    plt.close(fig)


def summary_slide(results):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
    fig.patch.set_facecolor(NAVY)
    fig.text(0.07, 0.92, "THE FINAL SCORE", color=ORANGE, fontsize=22,
             fontweight="bold")
    lines = [
        ("Toss winner wins", f"{results['myth1_toss_winner_win_pct']:.1f}%"),
        ("Chasing team wins", f"{results['myth2_chasing_win_pct']:.1f}%"),
        ("Choose field & win", f"{results['myth3_choose_field_win_pct']:.1f}%"),
        ("200+ score wins", f"{results['myth4_score_200_win_pct']:.1f}%"),
        ("POTM from winning team", f"{results['myth5_pom_winning_team_pct']:.1f}%"),
        ("Most match wins", f"{results['most_wins_team']} ({results['most_wins']})"),
    ]
    y = 0.82
    for label, value in lines:
        fig.text(0.07, y, label, color=LIGHT, fontsize=23)
        fig.text(0.93, y, value, color="white", fontsize=23,
                 fontweight="bold", ha="right")
        y -= 0.085
    fig.text(0.07, 0.31,
             "Skills used\nSQL  •  Python  •  Pandas  •  Matplotlib\n\n"
             "IBM Certificates\nSQL & Relational Databases 101\n"
             "Python for Data Science\nData Analysis with Python\n"
             "Data Visualization with Python",
             color=LIGHT, fontsize=19, va="top", linespacing=1.45)
    fig.text(0.07, 0.035, "Which IPL myth should I test next? Comment below.",
             color=TEAL, fontsize=20, fontweight="bold")
    fig.savefig(CHART_DIR / "06_summary.png", facecolor=NAVY)
    plt.close(fig)


def make_charts(results, season_scores):
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    cover_slide(results)

    slide(1, "Toss = Match?",
          "How often does the toss winner win the match?",
          ["Toss winner lost", "Toss winner won"],
          [100 - results["myth1_toss_winner_win_pct"],
           results["myth1_toss_winner_win_pct"]],
          "MOSTLY A MYTH", RED,
          "Winning the toss gives only a small edge.\nIt is close to a coin flip, not a guarantee.",
          "01_toss_myth.png")

    slide(2, "Chasing is easier?",
          "Chasing team vs team defending a total",
          ["Defending wins", "Chasing wins"],
          [results["myth2_defending_win_pct"], results["myth2_chasing_win_pct"]],
          "SLIGHTLY TRUE", GREEN,
          "Chasing teams win a little more often,\nbut defending is almost equally strong.",
          "02_chasing_myth.png")

    slide(3, "Always bowl first?",
          "Toss winner's success by their decision",
          ["Chose to bat", "Chose to field"],
          [results["myth3_choose_bat_win_pct"],
           results["myth3_choose_field_win_pct"]],
          "FIELDING FIRST HELPS", GREEN,
          "Captains who chose to field won more often\nthan captains who chose to bat.",
          "03_bowl_first_myth.png")

    slide(4, "200+ = Guaranteed win?",
          f"Team batting first scored 200+ ({results['myth4_score_200_matches']} matches)",
          ["Still lost", "Won the match"],
          [100 - results["myth4_score_200_win_pct"],
           results["myth4_score_200_win_pct"]],
          "MOSTLY TRUE, NOT SURE", ORANGE,
          "200+ is a strong total, but chases still\nsucceed often enough to keep fans nervous.",
          "04_score_200_myth.png")

    slide(5, "POTM only for winners?",
          "Player of the Match award by team result",
          ["From losing team", "From winning team"],
          [100 - results["myth5_pom_winning_team_pct"],
           results["myth5_pom_winning_team_pct"]],
          "ALMOST ALWAYS TRUE", GREEN,
          "A losing-team player very rarely gets\nPlayer of the Match, however well he played.",
          "05_potm_myth.png")

    summary_slide(results)

    # Extra chart: scoring trend by season
    fig, ax = plt.subplots(figsize=(12, 7), dpi=150)
    fig.patch.set_facecolor("white")
    ax.plot(season_scores.index, season_scores.values, color=ORANGE,
            marker="o", linewidth=3)
    ax.fill_between(season_scores.index, season_scores.values, alpha=0.15, color=ORANGE)
    ax.set_title("Average first-innings score by IPL season", fontsize=16, fontweight="bold")
    ax.set_xlabel("Season")
    ax.set_ylabel("Average runs")
    ax.grid(alpha=0.25)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "07_scoring_trend.png")
    plt.close(fig)


def make_pdf_and_excel(df, results):
    images = [Image.open(CHART_DIR / name).convert("RGB") for name in sorted(
        p.name for p in CHART_DIR.glob("0*.png")) if not name.startswith("07")]
    images[0].save(
        OUTPUT_DIR / "IPL-Myth-Buster-LinkedIn-Carousel.pdf",
        save_all=True, append_images=images[1:],
    )
    with pd.ExcelWriter(OUTPUT_DIR / "IPL-Myth-Buster-Data.xlsx") as writer:
        df.to_excel(writer, sheet_name="matches", index=False)
        pd.DataFrame([results]).T.rename(columns={0: "value"}).to_excel(
            writer, sheet_name="results"
        )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    download_data()
    df = load_matches()
    save_database(df)
    run_sql_queries()
    results, season_scores = analyse(df)
    make_charts(results, season_scores)
    make_pdf_and_excel(df, results)
    print(json.dumps(results, indent=2))
    print("\nDone. Open output/IPL-Myth-Buster-LinkedIn-Carousel.pdf")


if __name__ == "__main__":
    main()
