# PaperTrade — Indian Market Paper Trading Demo

A free, static, browser-based educational paper-trading simulator for Indian stock symbols.

## Features
- INR 10,00,000 default virtual starting balance.
- Change virtual starting balance at any time. The difference is applied to cash; open holdings remain unchanged.
- Simulated buy/sell orders, holdings, average cost, portfolio value, cash and P&L.
- Choose a simulation date and time for a trade; actual recorded time is stored separately.
- Best-effort quote refresh every 60 seconds using an unofficial third-party quote endpoint when available.
- Responsive dashboard. No desktop installation or local server required.

## Run / deploy
Open `index.html` in a browser, or publish this repository using GitHub Pages.

A workflow is included at `.github/workflows/pages.yml`. In GitHub, open **Settings → Pages** and select **GitHub Actions** as the build and deployment source. After that, pushes to `main` deploy the static site automatically. GitHub Pages is free for public repositories under the applicable GitHub plan and usage limits.

## Important limitations — read before using
- This first release is a **single-browser demo**, not a production multi-user platform. Portfolios are saved in the visitor's browser localStorage. They do not sync across devices and users cannot view each other's portfolios.
- There is no secure registration/login or shared cloud database yet. `database/schema.sql` is only a starting schema for a future backend and is not connected to this frontend.
- The quote endpoint is unofficial and may be delayed, blocked by browser CORS, rate limited, unavailable or inaccurate. This is **not a guaranteed live NSE/BSE feed** and must not be treated as exchange-authorized real-time data.
- The selected simulation date/time labels a simulated trade. It does not retrieve a historical market price. If a manual price is entered, it is simply the user's simulation input.
- No real orders, deposits, withdrawals or investment advice.

## Production requirements for multi-user access
To make accounts and portfolios available from any device, connect a hosted authentication service and database, enforce per-user access on the server, and move order/balance calculations to trusted server-side code. Use a market-data provider whose contract explicitly permits public display and redistribution. Do not put private API keys in browser JavaScript.
