# Working with GitHub Copilot

## Before asking for code
Open the PenguEats repository in VS Code. Ensure `.github/copilot-instructions.md` and the relevant `docs/` files are in the workspace.

## Recommended prompt pattern
"Read `.github/copilot-instructions.md` and the relevant project documents first. We are working on [one specific feature]. Before editing, explain the files and database tables involved and propose a small implementation plan. Do not change unrelated files. Explain the Python concepts as you go. Implement the smallest working step, add tests, and tell me exactly how to run them."

## Example prompts
- "Review the database design and identify missing constraints before writing schema.sql. Do not implement yet."
- "Implement only the SQLite connection helper and schema initialization. Explain foreign keys and transactions."
- "Add tests for the inventory FEFO selection rule before implementing the UI."
- "Review this order-completion workflow for double-deduction and transaction-rollback risks."
- "Explain this function line by line as if I am learning Python."

## Good development habits
- Ask Copilot to explain proposed changes before accepting large edits.
- Review every diff; do not blindly accept generated code.
- Run tests after each small change.
- Commit working milestones to Git.
- Keep sample data separate from production logic.
- Record actual decisions and issues in the development log.
- Never paste passwords, tokens or private credentials into prompts or source files.
