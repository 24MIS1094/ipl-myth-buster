-- Query 1: Myth 1 - How often does the toss winner win the match?
SELECT
    COUNT(*) AS decided_matches,
    SUM(toss_winner_won) AS toss_winner_wins,
    ROUND(100.0 * SUM(toss_winner_won) / COUNT(*), 1) AS toss_winner_win_percentage
FROM matches
WHERE result_type = 'normal';

-- Query 2: Myth 2 - Chasing vs defending (excluding rain-shortened matches)
SELECT
    COUNT(*) AS matches,
    SUM(chasing_team_won) AS chasing_wins,
    ROUND(100.0 * SUM(chasing_team_won) / COUNT(*), 1) AS chasing_win_percentage,
    SUM(batting_first_won) AS defending_wins,
    ROUND(100.0 * SUM(batting_first_won) / COUNT(*), 1) AS defending_win_percentage
FROM matches
WHERE result_type = 'normal' AND dl_applied = 0;

-- Query 3: Myth 3 - Bat first or field first after winning the toss?
SELECT
    toss_decision,
    COUNT(*) AS matches,
    SUM(toss_winner_won) AS wins,
    ROUND(100.0 * SUM(toss_winner_won) / COUNT(*), 1) AS win_percentage
FROM matches
WHERE result_type = 'normal'
GROUP BY toss_decision;

-- Query 4: Myth 4 - Does scoring 200+ batting first guarantee a win?
SELECT
    COUNT(*) AS matches_with_200_plus,
    SUM(batting_first_won) AS wins,
    ROUND(100.0 * SUM(batting_first_won) / COUNT(*), 1) AS win_percentage
FROM matches
WHERE result_type = 'normal'
  AND dl_applied = 0
  AND first_innings_score >= 200;

-- Query 5: Myth 5 - Player of the Match from the winning team?
SELECT
    COUNT(*) AS matches,
    SUM(pom_from_winning_team) AS pom_from_winner,
    ROUND(100.0 * SUM(pom_from_winning_team) / COUNT(*), 1) AS percentage
FROM matches
WHERE result_type = 'normal'
  AND player_of_match_team IS NOT NULL;

-- Query 6: Top 10 teams by match wins
SELECT team, matches_played, wins, toss_wins, win_percentage
FROM team_summary
ORDER BY wins DESC
LIMIT 10;

-- Query 7: Average first-innings score by season
SELECT
    season_year,
    COUNT(*) AS matches,
    ROUND(AVG(first_innings_score), 1) AS avg_first_innings_score,
    MAX(first_innings_score) AS highest_first_innings_score
FROM matches
WHERE result_type = 'normal' AND dl_applied = 0
GROUP BY season_year
ORDER BY season_year;
