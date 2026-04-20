from __future__ import annotations

import argparse
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

from .config import (
    BASE_URL,
    DEFAULT_CATEGORIES,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_TIMEOUT_MS,
    DEFAULT_WAIT_BETWEEN_ITEMS_MS,
    ITEMS_PATH_TEMPLATE,
    MAX_TARGET_PLUS,
    MIN_TARGET_PLUS,
)
from .exporter import CsvExporter
from .models import (
    ItemRecord,
    RefineIngredientRecord,
    RefineStepRecord,
    RefineTotalRecord,
)
from .selectors import MODAL, TAB_REFINEMENT
from .utils import (
    aggregate_ingredient_rows,
    extract_label_value,
    extract_money_from_text,
    extract_percent_for_target,
    first_int,
    slugify,
)


class ThangDbScraper:
    def __init__(
        self,
        browser: Browser,
        *,
        headed: bool,
        slow_mo: int,
        timeout_ms: int = DEFAULT_TIMEOUT_MS,
    ) -> None:
        self.browser = browser
        self.headed = headed
        self.slow_mo = slow_mo
        self.timeout_ms = timeout_ms
        self.context: BrowserContext = browser.new_context()
        self.page: Page = self.context.new_page()
        self.page.set_default_timeout(timeout_ms)

    def close(self) -> None:
        self.context.close()

    def scrape_categories(self, categories: Iterable[str]) -> tuple[
        list[ItemRecord],
        list[RefineStepRecord],
        list[RefineIngredientRecord],
        list[RefineTotalRecord],
    ]:
        items: list[ItemRecord] = []
        steps: list[RefineStepRecord] = []
        ingredients: list[RefineIngredientRecord] = []
        totals: list[RefineTotalRecord] = []

        for category in categories:
            print(f"Scraping category: {category}")
            category_items = self.scrape_category(category)
            items.extend(category_items)

            for item in category_items:
                item_steps, item_ingredients, item_totals = self.scrape_refinement_for_item(category, item)
                steps.extend(item_steps)
                ingredients.extend(item_ingredients)
                totals.extend(item_totals)
                time.sleep(DEFAULT_WAIT_BETWEEN_ITEMS_MS / 1000)

        return items, steps, ingredients, totals

    def scrape_category(self, category: str) -> list[ItemRecord]:
        url = f"{BASE_URL}{ITEMS_PATH_TEMPLATE.format(category=category)}"
        self.page.goto(url, wait_until="domcontentloaded")
        self.page.wait_for_timeout(1500)

        # Generic strategy: collect visible text blocks that look like item cards.
        # Once you inspect the live DOM, replace this with stronger selectors.
        texts = self.page.locator("body").inner_text().splitlines()
        found: list[ItemRecord] = []
        seen: set[str] = set()

        current_level = None
        for raw_line in texts:
            line = raw_line.strip()
            if not line:
                continue

            level_match = re.fullmatch(r"(\d+)", line)
            if level_match:
                current_level = int(level_match.group(1))
                continue

            # Heuristic: title-case-ish lines on these pages often represent item names.
            if len(line) < 3 or len(line) > 80:
                continue
            if any(token in line.lower() for token in ["type to filter", "head item", "thangdb", "home", "items", "maps", "npcs"]):
                continue
            if not re.search(r"[A-Za-z]", line):
                continue
            if line in seen:
                continue

            slug = slugify(line)
            seen.add(line)
            found.append(
                ItemRecord(
                    category=category,
                    item_name=line,
                    item_slug=slug,
                    level=current_level,
                )
            )

        print(f"  Found {len(found)} candidate items in {category}")
        return found

    def scrape_refinement_for_item(
        self,
        category: str,
        item: ItemRecord,
    ) -> tuple[list[RefineStepRecord], list[RefineIngredientRecord], list[RefineTotalRecord]]:
        url = f"{BASE_URL}{ITEMS_PATH_TEMPLATE.format(category=category)}?modal={item.item_slug}"
        self.page.goto(url, wait_until="domcontentloaded")
        self.page.wait_for_timeout(1200)

        modal_text = self.page.locator("body").inner_text()
        self._enrich_item_from_modal_text(item, modal_text)

        # Try to click the refinement tab if it exists.
        try:
            self.page.get_by_text("Refinement Calculator", exact=False).click(timeout=3000)
            self.page.wait_for_timeout(500)
        except Exception:
            # The page may already be showing the needed content, or the selector may need adjustment.
            pass

        refine_text = self.page.locator("body").inner_text()

        step_records: list[RefineStepRecord] = []
        ingredient_records: list[RefineIngredientRecord] = []
        total_records: list[RefineTotalRecord] = []

        # Because the current scaffold cannot inspect the live DOM here,
        # it parses whatever refinement text is already visible and assumes
        # the page can be switched to each target via URL or UI later.
        #
        # After you inspect the site, you may want to replace this loop with:
        # - fill/select target +1..+9
        # - read the current calculator state each time
        accumulated_dien = 0
        accumulated_ingredients: list[tuple[str, int]] = []

        for target_plus in range(MIN_TARGET_PLUS, MAX_TARGET_PLUS + 1):
            current_text = self._try_set_target_and_capture_text(item.item_name, target_plus)

            dien_cost = self._extract_dien_cost(current_text)
            success_percent = extract_percent_for_target(current_text, target_plus)
            refine_npc = self._extract_refine_npc(current_text)
            current_ingredients = self._extract_ingredients(current_text)

            step_records.append(
                RefineStepRecord(
                    category=category,
                    item_name=item.item_name,
                    item_slug=item.item_slug,
                    from_plus=target_plus - 1,
                    to_plus=target_plus,
                    success_percent=success_percent,
                    dien_cost=dien_cost,
                    refine_npc=refine_npc,
                )
            )

            for ingredient_name, ingredient_qty in current_ingredients:
                ingredient_records.append(
                    RefineIngredientRecord(
                        category=category,
                        item_name=item.item_name,
                        item_slug=item.item_slug,
                        from_plus=target_plus - 1,
                        to_plus=target_plus,
                        ingredient_name=ingredient_name,
                        ingredient_qty=ingredient_qty,
                    )
                )

            if dien_cost:
                accumulated_dien += dien_cost
            accumulated_ingredients.extend(current_ingredients)

            rolled_up = aggregate_ingredient_rows(accumulated_ingredients)
            for ingredient_name, total_qty in rolled_up.items():
                total_records.append(
                    RefineTotalRecord(
                        category=category,
                        item_name=item.item_name,
                        item_slug=item.item_slug,
                        target_plus=target_plus,
                        total_dien_cost=accumulated_dien,
                        ingredient_name=ingredient_name,
                        total_ingredient_qty=total_qty,
                    )
                )

        return step_records, ingredient_records, total_records

    def _try_set_target_and_capture_text(self, item_name: str, target_plus: int) -> str:
        # Best-effort placeholder logic.
        # First try direct text input fields, then just read the page if not possible.
        body_before = self.page.locator("body").inner_text()

        # Attempt 1: look for inputs and fill the target item name with +N.
        inputs = self.page.locator("input")
        count = min(inputs.count(), 5)
        if count >= 2:
            try:
                inputs.nth(0).fill(item_name)
                inputs.nth(1).fill(f"{item_name}+{target_plus}")
                self.page.wait_for_timeout(350)
                return self.page.locator("body").inner_text()
            except Exception:
                pass

        return body_before

    def _enrich_item_from_modal_text(self, item: ItemRecord, text: str) -> None:
        item.tribe = extract_label_value(text, "Tribe")
        item.kind = extract_label_value(text, "Kind")
        item.description = extract_label_value(text, "Description")
        item.level = first_int(extract_label_value(text, "Level") or "") or item.level
        item.durability = first_int(extract_label_value(text, "Durability") or "")
        item.size = extract_label_value(text, "Size")
        item.stack_size = first_int(extract_label_value(text, "Stack Size") or "")
        item.cost_dien = extract_money_from_text(text, "Cost")
        item.sell_dien = extract_money_from_text(text, "Sells for")
        item.repair_dien = extract_money_from_text(text, "Repair Cost")

        defense_match = re.search(r"Defense\s*:\s*([^\n]+)", text, re.IGNORECASE)
        if defense_match:
            item.defense = defense_match.group(1).strip()

        attack_match = re.search(r"Attack\s*:\s*([^\n]+)", text, re.IGNORECASE)
        if attack_match:
            item.attack = attack_match.group(1).strip()

    def _extract_dien_cost(self, text: str) -> int | None:
        # Matches patterns like "$240 Dien"
        match = re.search(r"\$?(\d+(?:,\d{3})*)\s*Dien", text, re.IGNORECASE)
        if not match:
            return None
        return int(match.group(1).replace(",", ""))

    def _extract_refine_npc(self, text: str) -> str | None:
        match = re.search(r"Refine at\s*:\s*([^\n]+)", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    def _extract_ingredients(self, text: str) -> list[tuple[str, int]]:
        rows: list[tuple[str, int]] = []
        # Matches patterns like "16x White Thread"
        for qty, name in re.findall(r"(\d+)x\s+([^\n]+)", text):
            cleaned = name.strip()
            if cleaned:
                rows.append((cleaned, int(qty)))
        # Some UIs may omit the x notation, so you can add more parsers here later.
        return rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scrape ThangDB item refinement data to CSV.")
    parser.add_argument(
        "--category",
        action="append",
        dest="categories",
        help="Category slug to scrape, e.g. rian. May be provided multiple times.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for CSV outputs.",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run browser in headed mode.",
    )
    parser.add_argument(
        "--slow-mo",
        type=int,
        default=0,
        help="Slow down Playwright actions by N milliseconds.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    categories = args.categories or DEFAULT_CATEGORIES

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headed, slow_mo=args.slow_mo)
        scraper = ThangDbScraper(browser, headed=args.headed, slow_mo=args.slow_mo)
        try:
            items, steps, ingredients, totals = scraper.scrape_categories(categories)
        finally:
            scraper.close()
            browser.close()

    exporter = CsvExporter(args.output_dir)
    exporter.export(items, steps, ingredients, totals)
    return 0
