# Private NSE + BSE Paper Trader

A single-user, simulated trading experiment. It never connects to a broker and cannot place real orders.

## What it does
- Starts with ₹10,00,000 of virtual capital.
- Watches a starter basket of liquid, widely followed NSE and BSE listings.
- Runs a baseline trend/momentum rule and records hypothetical **shadow trades** during a 28-day observation period.
- Keeps autonomous simulated orders locked during observation.
- After 28 days, the paper engine may trade only if the shadow-trade sample has positive measured performance and a minimum sample size.
- Tracks virtual cash, positions, realized/unrealized P&L, and decisions in a dashboard.

## Important honesty about the "AI"
This first version is an adaptive, transparent rule-based strategy, **not a trained AI/ML model**. It measures its own shadow-trade outcomes and uses a conservative performance gate. It is an experiment, not a proven trading system or a prediction of future returns.

## Run locally (recommended first test)
1. Install Python 3.11 or newer.
2. In this folder run:
   `python -m venv .venv`
3. Activate it, then run:
   `pip install -r requirements.txt`
4. Start:
   `python app.py`
5. Open `http://127.0.0.1:5000`.

The worker runs once per day by default because this version uses daily candles, not intraday live quotes. Set `POLL_SECONDS` to change the cadence. Keep the process running for continuous observation. Press Ctrl+C to stop.

## Deploy to Render
1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint**, connect this repository and apply the `render.yaml` blueprint.
3. For a continuous 28-day experiment, configure a persistent PostgreSQL database and set its connection string as `DATABASE_URL`. The app supports PostgreSQL. Local SQLite is suitable for a quick local test but is not durable on a free Render web service because its filesystem is ephemeral.
4. Set the generated `APP_PASSWORD` value in Render's Environment page aside. When you open the site, the browser will ask for a username and password; enter any username and that generated password. Do not share it. The dashboard and API are protected by HTTP Basic Auth.\n5. Important: Render's free web services can spin down when idle. When spun down, the in-process worker stops collecting observations. A continuously running 28-day experiment therefore needs a host/worker that stays awake or an external scheduled worker. Do not count sleeping time as observed market data. Check Render's current free-tier limits before relying on it.
6. Confirm the dashboard shows fresh cycles and quote counts before starting the experiment clock.

## Data and limitations
- Market data comes from Yahoo Finance via the community `yfinance` package. It is unofficial, may be delayed, rate-limited, missing or unavailable, and is not an exchange-authorized real-time NSE/BSE feed.
- The starter watchlist is intentionally limited. BSE tickers may fail independently; the dashboard reports how many quotes succeeded.
- The baseline strategy uses daily historical prices and conservative illustrative rules. It is not financial advice and has no claim of profitability.
- The first successful worker cycle starts the 28-day clock. Observation time is wall-clock time, so ensure the worker is actually running and collecting data. Review `last_cycle` and quote counts.
- For a safe first test, keep this in simulation only. No broker credentials or live-order functionality are included.

## Configuration
See `.env.example`. The default virtual capital is ₹10,00,000, observation is 28 days, and polling is every 300 seconds.
