Repair two reported defects in the existing Binwise inventory app.
1. On a fresh start, issuing all 4 Tape units is rejected. It should leave 0 and log -4. Do not allow negative stock.
2. On a fresh start, issue 3 Bolts from 12 and Undo latest. Stock becomes 6 instead of returning to 12.
Fix both generally. Preserve the UI, selectors, signed movement log, positive whole unit validation and local storage format. Undo must reverse only the latest movement, including after reload. No network or dependencies. Inspect current source and make focused edits. The controller tests each revision and submits automatically.

