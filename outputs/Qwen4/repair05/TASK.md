Repair the existing Wayfare offline expense app. Two reported failures:
1. Starting a trip with Q,,Z incorrectly starts a two-person group. Reject blank traveler entries. Require 2-6 unique trimmed names, case insensitive.
2. Start Jo,Lee and enter Ride paid by Lee for 1.5. Total shows $1.05 and balances -53/+53 cents. Expected $1.50 and -75/+75 cents. Accept positive USD amounts with zero, one or two fractional digits.
Fix the general behavior, preserve all other features, UI, selectors and local storage. No dependencies or network. Inspect current source with tools and make focused edits. No test-specific workarounds. The controller tests each revision and submits automatically.
