from pathlib import Path

BASE_URL = "https://db.thangglobal.com"
ITEMS_PATH_TEMPLATE = "/items/{category}"
DEFAULT_OUTPUT_DIR = Path("output")

# Start with the categories you care about and expand later.
DEFAULT_CATEGORIES = [
    "rian",
]

# Target refinement range.
MIN_TARGET_PLUS = 1
MAX_TARGET_PLUS = 9

# Safety / automation tuning.
DEFAULT_TIMEOUT_MS = 20_000
DEFAULT_WAIT_BETWEEN_ITEMS_MS = 100
