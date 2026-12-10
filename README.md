# Private NSE + BSE Paper Trader — GitHub Actions edition

A single-user simulated trading experiment that runs short Python jobs on GitHub-hosted runners. It does not need your PC to stay on and does not connect to a broker.

## How GitHub runs it

- `.github/workflows/paper-trader.yml` runs on weekdays after the Indian market close (scheduled for 18:15 IST) and can also be started manually.
- `runner.py` runs one analysis cycle and exits. GitHub Actions supplies the temporary Python runtime.
- The SQLite experiment database, `papertrader.db`, is committed back to this repository after each successful run so the next job can continue from the previous state.
- The first successful cycle that receives usable market quotes starts the 28-day observation clock.
- During observation, the engine records hypothetical shadow trades only. Simulated portfolio orders remain locked until the observation period ends and the measured performance gate is positive.
- After the observation phase, it can create simulated BUY/SELL orders. No real orders are possible.

## Setup

1. Open this repository's **Actions** tab.
2. If GitHub asks, enable Actions for this repository.
3. Open **Paper trader market cycle** and choose **Run workflow** to test the first cycle.
4. Open the run and inspect its logs. Confirm it reports a successful cycle and a non-zero usable quote count.
5. Check that `papertrader.db` appears in the repository and the workflow commits updated state. Scheduled weekday runs then continue automatically.

If the quote count is zero, the observation clock does not start. Check the workflow logs and try a later run; Yahoo Finance data is unofficial and can fail or be rate-limited.

## Configuration

- Virtual capital: ₹10,00,000
- Markets: NSE and BSE starter watchlist
- Observation: 28 calendar days from the first successful data cycle
- Schedule: weekdays after market close
- Maximum simulated positions: 5
- No real broker connection, API keys, or live-order capability

Edit the environment values in `.github/workflows/paper-trader.yml` to change the configuration.

## Important limitations

- **Not a continuously running server:** GitHub Actions starts a temporary runner for each scheduled job, runs one cycle, saves the database, and shuts down. Scheduled starts can be delayed.
- **Not an intraday/live trading engine:** It uses daily historical candles via the community `yfinance` package. Quotes may be delayed, missing, inaccurate, rate-limited or unavailable, and are not an exchange-authorized real-time NSE/BSE feed.
- **Not trained AI:** The starter strategy is transparent trend/momentum rules, not a trained AI/ML model. It tests hypothetical outcomes and does not guarantee returns.
- **Public database:** The repository is currently public, so `papertrader.db` and its simulated trade history will also be public. Do not store personal information, passwords, broker credentials or API secrets in it. Make the repository private if you do not want the experiment history public.
- GitHub Actions is suitable for a once-per-day educational experiment, not a production trading system or 24/7 process.

## Local test (optional)

```bash
pip install -r requirements.txt
python runner.py
```

The runner performs one cycle and exits. The Flask dashboard is not hosted by GitHub Actions; use the Actions run logs to monitor jobs.
