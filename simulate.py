import json
import math
import random
from datetime import datetime, timezone
import pandas as pd
import ssl

ssl._create_default_https_context = ssl._create_unverified_context

# ==========================================
# 1. CONFIGURATION & ELO PARAMETERS
# ==========================================
SEASON = 2026
NUM_SIMULATIONS = 1000
SAMPLE_UNIVS_TO_SAVE = 100

BASE_ELO = 1500.0
HOME_ADVANTAGE = 48.0
K_FACTOR = 20.0

NFL_DIVISIONS = {
    "AFC": {
        "East": ["BUF", "MIA", "NE", "NYJ"],
        "North": ["BAL", "CIN", "CLE", "PIT"],
        "South": ["HOU", "IND", "JAX", "TEN"],
        "West": ["DEN", "KC", "LV", "LAC"]
    },
    "NFC": {
        "East": ["DAL", "NYG", "PHI", "WAS"],
        "North": ["CHI", "DET", "GB", "MIN"],
        "South": ["ATL", "CAR", "NO", "TB"],
        "West": ["ARI", "LA", "SEA", "SF"]
    }
}

BASE_URL = "https://raw." + "githubusercontent.com"
DATA_URL = f"{BASE_URL}/nflverse/nfldata/master/data/games.csv"

# ==========================================
# 2. ELO & SEEDING FUNCTIONS
# ==========================================
def win_probability(elo_a: float, elo_b: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((elo_b - elo_a) / 400.0))

def update_elo(home_elo: float, away_elo: float, home_score: int, away_score: int):
    adjust_home_elo = home_elo + HOME_ADVANTAGE
    expected_home = win_probability(adjust_home_elo, away_elo)

    if home_score > away_score:
        actual_home = 1.0
    elif away_score > home_score:
        actual_home = 0.0
    else:
        actual_home = 0.5

    point_diff = abs(home_score - away_score)
    elo_diff = abs(adjust_home_elo - away_elo)
    mov_multiplier = math.log(point_diff + 1.0) * (2.2 / ((elo_diff * 0.001) + 2.2))

    shift = K_FACTOR * mov_multiplier * (actual_home - expected_home)
    return home_elo + shift, away_elo - shift

def seed_conference(conf_name: str, sim_wins: dict, sim_elo: dict) -> list:
    """Returns Seeds #1-#7 for a given conference (4 division winners + 3 wild cards)."""
    div_winners = []
    wild_card_pool = []

    for div_name, div_teams in NFL_DIVISIONS[conf_name].items():
        sorted_div = sorted(div_teams, key=lambda t: (sim_wins[t], sim_elo[t]), reverse=True)
        div_winners.append(sorted_div[0])
        wild_card_pool.extend(sorted_div[1:])

    seeds_1_to_4 = sorted(div_winners, key=lambda t: (sim_wins[t], sim_elo[t]), reverse=True)
    seeds_5_to_7 = sorted(wild_card_pool, key=lambda t: (sim_wins[t], sim_elo[t]), reverse=True)[:3]

    return seeds_1_to_4 + seeds_5_to_7

# ==========================================
# 3. DATA FETCHING & SANITY CHECKS
# ==========================================
print("Fetching live NFL schedule data...")
df = pd.read_csv(DATA_URL)

season_games = df[(df["season"] == SEASON) & (df["game_type"] == "REG")]
assert len(season_games) == 272, f"Expected 272 regular season games, found {len(season_games)}"

completed = season_games[season_games["result"].notna()].sort_values(["week", "gameday"])
remaining = season_games[season_games["result"].isna()].sort_values(["week", "gameday"])

print(f"Loaded {SEASON} Season: {len(completed)} completed games, {len(remaining)} remaining")

# ==========================================
# 4. COMPUTE CURRENT ELO & STANDINGS
# ==========================================
teams = sorted(season_games["home_team"].unique())
current_elo = {team: BASE_ELO for team in teams}
current_wins = {team: 0.0 for team in teams}
current_losses = {team: 0.0 for team in teams}

for _, row in completed.iterrows():
    home, away = row["home_team"], row["away_team"]
    h_score, a_score = int(row["home_score"]), int(row["away_score"])

    if h_score > a_score:
        current_wins[home] += 1
        current_losses[away] += 1
    elif a_score > h_score:
        current_wins[away] += 1
        current_losses[home] += 1
    else:
        current_wins[home] += 0.5
        current_wins[away] += 0.5

    new_h, new_a = update_elo(current_elo[home], current_elo[away], h_score, a_score)
    current_elo[home] = new_h
    current_elo[away] = new_a

# ==========================================
# 5. MONTE CARLO SIMULATION (1,000 RUNS)
# ==========================================
print(f"Running {NUM_SIMULATIONS} Monte Carlo Simulations...")

remaining_list = list(
    zip(remaining["week"], remaining["home_team"], remaining["away_team"], remaining["location"])
)

total_sim_wins = {team: 0.0 for team in teams}
playoff_appearances = {team: 0 for team in teams}
division_titles = {team: 0 for team in teams}
first_seeds = {team: 0 for team in teams}
saved_universes = []

for sim_id in range(1, NUM_SIMULATIONS + 1):
    sim_elo = current_elo.copy()
    sim_wins = current_wins.copy()
    sim_game_results = []

    for week, home, away, location in remaining_list:
        h_adv = 0.0 if location == "Neutral" else HOME_ADVANTAGE
        prob_home = win_probability(sim_elo[home] + h_adv, sim_elo[away])

        if random.random() < prob_home:
            winner, loser = home, away
            sim_wins[home] += 1.0
            sim_elo[home], sim_elo[away] = update_elo(sim_elo[home], sim_elo[away], 24, 17)
        else:
            winner, loser = away, home
            sim_wins[away] += 1.0
            sim_elo[home], sim_elo[away] = update_elo(sim_elo[home], sim_elo[away], 17, 24)

        if sim_id <= SAMPLE_UNIVS_TO_SAVE:
            sim_game_results.append({
                "week": int(week),
                "home": home,
                "away": away,
                "winner": winner,
                "loser": loser,
                "home_prob": round(prob_home * 100, 1)
            })

    afc_seeds = seed_conference("AFC", sim_wins, sim_elo)
    nfc_seeds = seed_conference("NFC", sim_wins, sim_elo)

    for team in teams:
        total_sim_wins[team] += sim_wins[team]

    for conf_seeds in (afc_seeds, nfc_seeds):
        first_seeds[conf_seeds[0]] += 1
        for idx, team in enumerate(conf_seeds):
            playoff_appearances[team] += 1
            if idx < 4:
                division_titles[team] += 1

    if sim_id <= SAMPLE_UNIVS_TO_SAVE:
        saved_universes.append({
            "universe_id": sim_id,
            "afc_seeds": [
                {"seed": i + 1, "team": t, "wins": sim_wins[t], "final_elo": round(sim_elo[t], 1)}
                for i, t in enumerate(afc_seeds)
            ],
            "nfc_seeds": [
                {"seed": i + 1, "team": t, "wins": sim_wins[t], "final_elo": round(sim_elo[t], 1)}
                for i, t in enumerate(nfc_seeds)
            ],
            "games": sim_game_results
        })

# ==========================================
# 6. EXPORT JSON RESULTS FOR FRONTEND
# ==========================================
summary_data = {
    "meta": {
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "season": SEASON,
        "num_simulations": NUM_SIMULATIONS,
        "completed_games": len(completed),
        "remaining_games": len(remaining),
        "sample_universes_saved": SAMPLE_UNIVS_TO_SAVE
    },
    "teams": sorted([
        {
            "team": t,
            "current_elo": round(current_elo[t], 1),
            "current_wins": int(current_wins[t]),
            "current_losses": int(current_losses[t]),
            "projected_wins": round(total_sim_wins[t] / NUM_SIMULATIONS, 1),
            "playoff_prob": round(playoff_appearances[t] / NUM_SIMULATIONS * 100, 1),
            "div_prob": round(division_titles[t] / NUM_SIMULATIONS * 100, 1),
            "first_seed_prob": round(first_seeds[t] / NUM_SIMULATIONS * 100, 1)
        }
        for t in teams
    ], key=lambda x: x["playoff_prob"], reverse=True)
}

with open("summary_data.json", "w") as f:
    json.dump(summary_data, f, indent=2)

with open("sample_universes.json", "w") as f:
    json.dump(saved_universes, f, indent=2)

print("\n--- Top 10 Teams by Projected Playoff Odds ---")
for t in summary_data["teams"][:10]:
    print(f"{t['team']:<4}| Record: {t['current_wins']}-{t['current_losses']} | ELO: {t['current_elo']} | Playoff: {t['playoff_prob']}% | Div: {t['div_prob']}% | #1 Seed: {t['first_seed_prob']}%")

print("\nSimulation complete. Results saved to summary_data.json and sample_universes.json")
