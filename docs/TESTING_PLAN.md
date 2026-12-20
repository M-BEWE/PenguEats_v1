# PenguEats – Testing Plan

## Testing approach
- Unit tests: individual calculations and business rules.
- Database integration tests: persistence, constraints and transactions.
- Workflow tests: complete order from validation through stock deduction and financial recording.
- Manual UI tests: navigation, forms, error messages, readability and empty states.

## Critical test scenarios
1. Receive a valid fish batch; verify remaining quantity.
2. Reject zero/negative stock receipt.
3. Flag a batch that is expired.
4. Flag a batch inside the near-expiry threshold.
5. Exclude expired stock from recipe availability.
6. Reject an order when usable stock is insufficient.
7. Complete a valid order and verify exact stock deduction.
8. Attempt to complete the same order twice; verify no duplicate deduction.
9. Force a failure during order completion; verify transaction rollback.
10. Verify COGS uses actual consumed batch costs.
11. Reconcile revenue, COGS, expenses, gross profit and net profit against hand-calculated examples.
12. Verify customer preferences use completed orders only.
13. Close and reopen the application; verify records persist.

## Evidence for oral report
Capture genuine screenshots of working features and retain actual test results. Report both passing and failing tests honestly, including fixes made.
