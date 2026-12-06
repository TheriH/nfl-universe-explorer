# 2026 NFL Playoff Odds & Universe Explorer

An automated Monte Carlo simulation pipeline and interactive web explorer built with Python, Plotly.js, and GitHub Actions.

## Architecture & Pipeline
- **Data Ingestion & Validation (`simulate.py`):** Fetches live 2026 NFL schedule and score data from `nflverse`, verifies dataset completeness via automated assertions, and computes dynamic Elo ratings with home-field advantage and margin-of-victory adjustments.
- **Monte Carlo Simulation:** Simulates the remaining regular-season schedule 1,000 times using real NFL conference and division seeding rules (4 division winners + 3 wild cards per conference).
- **Automated Weekly Updates (`.github/workflows/update_model.yml`):** A GitHub Actions cron job runs every Tuesday morning after Monday Night Football, regenerates `summary_data.json` and `sample_universes.json`, and commits the updated payloads automatically.
- **Frontend (`index.html`, `style.css`, `app.js`):** Responsive editorial layout featuring an interactive Plotly probability chart and a "Draw a Random Universe" timeline explorer.
