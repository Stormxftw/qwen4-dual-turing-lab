# Repair Shop Work Order App

A single-page local work-order tracker for a repair shop clerk.

## Features

- Create and edit work orders with customer, equipment, description, parts cost, labor hours, hourly rate, and status.
- Statuses: Received, Diagnosing, Repairing, Completed.
- Automatic total calculation (parts + hours × rate), rounded half-up to the nearest cent.
- Search by customer or equipment (case-insensitive) combined with a status filter.
- Persists all data in localStorage across reloads.
- Responsive layout for 390px–1280px screens.

## Launch

Open `index.html` in any modern browser. No server or dependencies required.

```bash
# macOS
open index.html

# Linux
xdg-open index.html

# Windows
start index.html
```

## Test

1. Fill in the form fields and click **Save Order**.
2. Verify the order appears in the list with correct total.
3. Click **Edit** on an order, change fields, and click **Update Order**.
4. Use the search box and status filter to narrow results.
5. Reload the page to confirm persistence.