# Bench Repair - Ticket Manager

Single-page app for electronics repair shop ticket management.

## Files
- index.html: semantic structure with form, toolbar, summary, ticket list
- style.css: responsive grid, mobile-first, system fonts, focus styles
- app.js: localStorage CRUD, validation, search/filter, rendering

## Data
- Array of {id, customer, device, price(cents), status} in localStorage key "tickets"
- Status: Open, Ready, Collected
- Price stored as integer cents, displayed as $X.XX

## UI
- Form: customer, device, price, status fields with save button
- Toolbar: search input, filter select
- Summary: count and total (all jobs, not filtered)
- Ticket list: cards with edit/delete buttons, class "ticket"
- Empty state message when no tickets

## Behavior
- Add/edit in same form, edit fills form, save updates
- Live search (customer OR device substring) + status filter
- Validate: nonblank customer/device, nonneg price
- Plain text rendering (textContent)</think>PLAN.md
# Bench Repair - Ticket Manager

Single-page app for electronics repair shop ticket management.

## Files
- index.html: semantic structure with form, toolbar, summary, ticket list
- style.css: responsive grid, mobile-first, system fonts, focus styles
- app.js: localStorage CRUD, validation, search/filter, rendering

## Data
- Array of {id, customer, device, price(cents), status} in localStorage key "tickets"
- Status: Open, Ready, Collected
- Price stored as integer cents, displayed as $X.XX

## UI
- Form: customer, device, price, status fields with save button
- Toolbar: search input, filter select
- Summary: count and total (all jobs, not filtered)
- Ticket list: cards with edit/delete buttons, class "ticket"
- Empty state message when no tickets

## Behavior
- Add/edit in same form, edit fills form, save updates
- Live search (customer OR device substring) + status filter
- Validate: nonblank customer/device, nonneg price
- Plain text rendering (textContent)
