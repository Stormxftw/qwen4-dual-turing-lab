# Wayfare — shared trip expenses

Build a polished, responsive single-page app for friends to settle one shared trip. Start empty. Use only index.html, style.css, app.js and README.md. No network, dependencies or backend. Use separate linked files, no inline scripts. Local browser storage must restore the group, expenses and balances on reload.

1. Start a trip with 2 to 6 unique names entered comma-separated. Trim whitespace, reject blanks and case-insensitive duplicates. Keep membership fixed until Reset.
2. Add an expense with a nonblank description, one payer selected from the group and positive USD amount with no more than two decimal places. Show every expense with payer, description, amount and a delete button. Allow identical expense descriptions. Deleting one updates all results. Reset clears the saved trip.
3. Show total spent and each traveler's balance (paid minus owed). Split the whole trip total equally using integer cents, awarding any extra cents of cost to earliest names in input order. Positive balance means receives, negative means owes. Show a valid list of transfers clearing the balances with no zero payments or self payments. Show a settled state when none needed.
4. Make it attractive at 1280px and usable at 390px. Label inputs, handle long names and descriptions, render user text safely. Include usage notes in README.md.

DOM contract for automated tests:
#names text input and #start button. #description, #amount inputs, #payer select (option text is the name), #add button and #reset button. Each expense row has class expense and contains button.delete. #total contains only a USD amount. One .balance row per person in original order contains their name and .net showing signed dollars (negative uses ASCII minus, positive may omit plus). Each .transfer row contains .from and .to with exact names and .sum with dollar amount. Format money with two decimal places. Use native confirm or no confirmation for reset/delete. Do not use blocking alerts.
