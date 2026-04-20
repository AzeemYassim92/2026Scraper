"""
All selectors live here so you can adjust them quickly once you inspect the site.

These are best-effort guesses based on the screenshots and common component patterns.
If the scraper fails, start here first.
"""

# Category page
ITEM_CARD = "div[class*='card'], article, .item-card"
ITEM_CARD_NAME = "h1, h2, h3, h4, strong"
FILTER_INPUT = "input[placeholder*='filter'], input[placeholder*='Filter']"

# Modal / tabs
MODAL = "div[role='dialog'], .modal, .modal-content"
TAB_ITEM = "text=Pompon"  # only used as fallback debug reference
TAB_DROPS_FROM = "text=Drops From"
TAB_REFINEMENT = "text=Refinement Calculator"
CLOSE_BUTTON = "button:has-text('Close'), .modal button[aria-label='Close']"

# Item details labels inside modal
DETAIL_PANEL_TEXT = "body"

# Refinement calculator fields
REFINE_FROM_INPUT = "input"
REFINE_TO_INPUT = "input"
REFINE_SECTION_TEXT = "body"

# Optional helpers
REQUIRED_ITEMS_SECTION_TEXT = "text=Required Items"
REFINE_CHANCES_SECTION_TEXT = "text=Refinement chances"
