# Wayfare — Shared Trip Expenses

A single-page app for friends to split and settle shared trip expenses. No server, no dependencies — runs entirely in the browser with localStorage persistence.

## Usage

1. **Start a Trip** — Enter 2–6 traveler names separated by commas (e.g. `Alice, Bob, Charlie`). Click **Start Trip**. Names must be unique (case-insensitive).
2. **Add Expenses** — Enter a description, pick the payer from the dropdown, type a positive USD amount (up to two decimals), and click **Add Expense**.
3. **View Balances** — The app shows total spent, each person's net balance (positive = receives, negative = owes), and a list of transfers to settle up.
4. **Delete / Reset** — Click the delete button on any expense to remove it. Click **Reset Trip** to clear everything and start over.

## How Splits Work

The total is divided equally among all travelers using integer cents. Any remainder cents are assigned to the earliest names in input order. Balances are computed as amount paid minus amount owed. Transfers are generated to minimize the number of payments needed to clear all balances.

## Data Persistence

All data is saved to localStorage and restored automatically on page reload. Resetting clears the stored trip.

## Files

- `index.html` — markup
- `style.css` — responsive styles
- `app.js` — application logic
- `README.md` — this file
