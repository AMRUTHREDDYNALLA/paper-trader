# NSE + BSE Paper Trader — GitHub Actions

A private-use, simulated trading experiment executed by short jobs on GitHub-hosted runners. It does not need your PC to stay on and has no broker connection.

## Experiment settings

- Virtual starting capital: ₹3,00,000
- Watchlist: selected NSE and BSE listings
- Observation phase: 28 calendar days from the first successful data cycle
- Scheduled sampling: every 5 minutes during regular Indian market hours, Monday–Friday
- Price source: Yahoo Finance one-minute intraday candles where available; daily candles are used for trend indicators
- Maximum simulated positions: 5
- All orders are simulated. No real-money trading is possible.

## Start / monitor

1. Open the repository's **Actions** tab.
2. Enable Actions if GitHub asks.
3. Select **Paper trader market cycle** and click **Run workflow** for an initial test during market hours.
4. Inspect logs for the number of symbols with usable quotes.
5. The scheduled workflow will run on weekdays from the next eligible market session. GitHub may delay scheduled jobs.

The runner skips cycles outside 09:15–15:30 India time. The 28-day observation clock starts only after the first successful cycle with usable quotes. During observation it records hypothetical shadow trades only. After 28 days, simulated portfolio orders remain conditional on the strategy's performance gate.

## Data-feed and runtime limitations

- This is **near-live sampling, not a guaranteed real-time exchange feed**. Yahoo Finance is an unofficial source; one-minute candles can be delayed, missing, throttled, or unavailable for individual NSE/BSE symbols.
- GitHub Actions is not a 24/7 server. Each run starts a temporary runner, executes one cycle, saves state, and shuts down. Five-minute schedules can be delayed or skipped; they are not suitable for precise execution.
- The strategy is transparent trend/momentum rules, not a trained AI model or a prediction system.
- State is saved in `papertrader.db` committed to this repository. If the repository is public, the database and trading history are public too. Make the repository private if you want the experiment history private. Never commit personal information, passwords, or broker credentials.
- The workflow saves state in Git. Do not run overlapping copies of the experiment.

## Local one-cycle test

```bash
pip install -r requirements.txt
python runner.py
```
