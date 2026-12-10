# PaperTrade — Indian Market Paper Trading Demo

A free, static, browser-based educational paper-trading simulator for Indian stock symbols.

## Features
- INR 10,00,000 default virtual starting balance.
- Change virtual starting balance at any time. The difference is applied to available cash; open holdings remain unchanged.
- Simulated buy/sell orders, holdings, average cost, portfolio value, cash and P&L.
- Choose a simulation date and time for each trade; actual recorded time is stored separately.
- Best-effort quote refresh every 60 seconds using an unofficial third-party quote endpoint when available.
- Responsive dashboard. No desktop installation or local server required.

## Publish with GitHub Pages
1. Open this repository's **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**.
3. Select branch **main** and folder **/(root)**, then save.
4. Wait for GitHub Pages to publish. The site URL will appear in Settings → Pages.

GitHub Pages is free for public repositories within GitHub's applicable plan and usage limits. It serves this static frontend only; it does not run a backend.

## Important limitations — read before using
- This first release is a **single-browser demo**, not a production multi-user platform. Portfolios are saved in the visitor's browser localStorage. They do not sync across devices and users cannot view each other's portfolios.
- There is no secure registration/login or shared cloud database yet. `database/schema.sql` is only a draft for a future backend and is not connected to this frontend.
- The quote endpoint is unofficial and may be delayed, blocked by browser CORS, rate limited, unavailable or inaccurate. This is **not a guaranteed live NSE/BSE feed** and must not be treated as exchange-authorized real-time data.
- The selected simulation date/time labels a simulated trade. It does not retrieve a historical market price. If a manual price is entered, it is simply the user's simulation input.
- No real orders, deposits, withdrawals or investment advice.

## Production requirements for multi-user access
To make accounts and portfolios available from any device, connect a hosted authentication service and database, enforce per-user access on the server, and move order/balance calculations to trusted server-side code. Use a market-data provider whose contract explicitly permits public display and redistribution. Do not put private API keys in browser JavaScript.
