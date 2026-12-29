# Repair Shop Work Orders

A polished, responsive single-page app for one repair shop clerk to create,
edit, search and track work orders. Built with plain HTML, CSS and JavaScript —
no dependencies, no network access.

## Features

- Create and edit work orders with customer, equipment, job description,
  parts (USD), labor hours, hourly rate (USD) and status.
- Statuses: Received → Diagnosing → Repairing → Completed (changed via editing).
- Validation: text fields are trimmed and required; numbers must be finite,
  nonnegative, with at most two decimals.
- Total = parts + hours × rate, rounded to the nearest cent (half up),
  shown in USD.
- Orders persist in `localStorage` and survive reloads.
- Search by customer or equipment substring (case-insensitive), combined
  with a status filter.
- Same-name customers are supported (each order is a separate record).
- All user-entered text is rendered literally (no HTML injection).
- No blocking dialogs; errors appear inline.
- Responsive layout that fits 390px phones and 1280px desktops.

## Files

- `index.html` — page structure and form controls
- `style.css` — styling and responsive layout
- `app.js` — validation, persistence, rendering, search/filter
- `README.md` — this file

## Launch

Open `index.html` directly in any modern browser (double-click it, or use a
local static server if you prefer):

```
# Option 1: just open the file
open index.html        # macOS
xdg-open index.html    # Linux

# Option 2: serve locally (any static server works)
python3 -m http.server 8000
# then visit http://localhost:8000/
```

## Test

1. **Create**: fill Customer, Equipment, Description, Parts, Hours, Rate;
   pick a Status; click **Save Order**. The order appears in the list with
   its total (parts + hours × rate, rounded half-up to cents).
2. **Validate**: try blank text fields or values like `1.234`, `-5`, `abc` —
   an inline error appears and nothing is saved.
3. **Edit**: click **Edit** on an order; the form loads that record. Change
   the status (e.g. to Completed) and click **Update Order** — the order
   updates in place and the form resets to create mode.
4. **Persist**: reload the page; all orders, totals and statuses remain.
5. **Search/Filter**: type a customer or equipment substring in Search
   (case-insensitive) and combine with the Status filter (All + four
   statuses).
6. **Responsive**: resize the window (or use device emulation) at 390px and
   1280px — the layout adapts without horizontal scrolling.