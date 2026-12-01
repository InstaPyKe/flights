# ALMAI PREDICTOR — Static Cloudflare Pages Architecture

Completely static football intelligence website and JSON data distribution layer powered by **GitHub Actions** and **Cloudflare Pages**, with **zero backend servers, zero databases, zero Workers/Functions, and zero paid APIs**.

## Architecture Overview

- **Data Source**: [OpenFootball (`football.json`)](https://github.com/openfootball/football.json) — **CC0 1.0 Universal (Public Domain Dedication)**.
- **Scheduled Automation**: `.github/workflows/update-football-data.yml` runs on a 6-hour schedule (and manual `workflow_dispatch`) to collect, normalize, deduplicate, generate transparent historical Poisson predictions, validate all 6 JSON files, preserve historical results permanently, and commit only when data actually changes.
- **Static Hosting**: **Cloudflare Pages** serves `public/` directly as static assets (HTML/CSS/JS + `/data/*.json`).
- **Flutter Integration**: The ALMAI PREDICTOR mobile app reads `/data/metadata.json` first to check `version`/`contentHash` and avoids re-downloading unchanged static JSON files.

## Published Static JSON Files

| Path | Purpose |
| --- | --- |
| `/data/competitions.json` | Supported competitions, seasons, source license & counts |
| `/data/fixtures.json` | Upcoming & non-finished fixtures in UTC (never assumes `LIVE` or fabricates `0-0`) |
| `/data/live.json` | Honest live coverage status (`DATA_UNAVAILABLE` when no verified free live stream exists) |
| `/data/results.json` | Permanently preserved historical full-time results |
| `/data/predictions.json` | Transparent historical Poisson estimates (`1X2` totals strictly 100%) + leak-free walk-forward backtest |
| `/data/metadata.json` | Version, contentHash, last successful update, source license, freshness & sync status |

## Cloudflare Pages Deployment Settings

1. Push this `flights/` folder to your GitHub repository.
2. In **Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git**:
   - **Framework preset**: `None`
   - **Build command**: *(leave empty)*
   - **Build output directory**: `public`
3. In GitHub repository **Settings → Actions → General → Workflow permissions**, ensure **Read and write permissions** is enabled so `update-football-data.yml` can commit updated `public/data/*.json`.
4. Trigger **Actions → Update Football Data (OpenFootball CC0) → Run workflow** to run the first live collection immediately. Cloudflare Pages automatically redeploys whenever `public/data/*.json` updates.

## Local Validation

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/collect_football_data.py
```
