# Demo board created the first time the database is set up.
# Must match docs/example-board.json (checked by tests).

USER_ID = "user-1"
USERNAME = "user"
PASSWORD = "password"
BOARD_ID = "board-1"

COLUMNS = [
    ("col-backlog", "Backlog", ["card-1", "card-2"]),
    ("col-discovery", "Discovery", ["card-3"]),
    ("col-progress", "In Progress", ["card-4", "card-5"]),
    ("col-review", "Review", ["card-6"]),
    ("col-done", "Done", ["card-7", "card-8"]),
]

CARDS = {
    "card-1": ("Align roadmap themes", "Draft quarterly themes with impact statements and metrics."),
    "card-2": ("Gather customer signals", "Review support tags, sales notes, and churn feedback."),
    "card-3": ("Prototype analytics view", "Sketch initial dashboard layout and key drill-downs."),
    "card-4": ("Refine status language", "Standardize column labels and tone across the board."),
    "card-5": ("Design card layout", "Add hierarchy and spacing for scanning dense lists."),
    "card-6": ("QA micro-interactions", "Verify hover, focus, and loading states."),
    "card-7": ("Ship marketing page", "Final copy approved and asset pack delivered."),
    "card-8": ("Close onboarding sprint", "Document release notes and share internally."),
}
