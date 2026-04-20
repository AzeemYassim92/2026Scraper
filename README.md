# ThangDB Refinement Scraper

A Python scaffold for scraping public item and refinement-calculator data from ThangDB and exporting the results to CSV files that can be imported into Google Sheets.

## Why this version does **not** use SQLite

Because your target data is effectively static, SQLite is optional rather than required.

This scaffold exports directly to flat files:
- `items.csv`
- `refine_steps.csv`
- `refine_ingredients.csv`
- `refine_totals.csv`

That keeps the workflow simple:
1. scrape once
2. review the CSVs
3. import them into Google Sheets

If you later decide you want local querying or joins, SQLite can be added without changing the core scraper much.

## What this scaffold assumes

From your screenshots, the site appears to have:
- category pages like `https://db.thangglobal.com/items/rian`
- item cards
- an item modal
- a `Refinement Calculator` tab inside the modal
- a target selector like `Pompon+9`
- required items, dien cost, and refinement chances

Because I could not directly inspect the live site from this environment, **the selectors in `selectors.py` are intentionally isolated** so you can tweak them quickly if the HTML differs.

## Project structure

```text
thangdb_scraper/
├─ README.md
├─ requirements.txt
├─ .gitignore
├─ run.py
└─ src/
   └─ thangdb_scraper/
      ├─ __init__.py
      ├─ config.py
      ├─ models.py
      ├─ selectors.py
      ├─ utils.py
      ├─ exporter.py
      └─ scraper.py
```

## Setup

### 1. Create and activate a virtual environment

#### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
python -m playwright install
```

## Run

### Scrape one tribe/category

```powershell
python run.py --category rian
```

### Scrape multiple categories

```powershell
python run.py --category rian --category kanhoa --category on-du-sham
```

### Use headed mode so you can watch it work

```powershell
python run.py --category rian --headed
```

### Slow it down for debugging

```powershell
python run.py --category rian --headed --slow-mo 300
```

## Output

Files are written to `output/`:

- `items.csv` – basic item metadata
- `refine_steps.csv` – per-item, per-target refinement chance and dien cost
- `refine_ingredients.csv` – ingredient rows for each target level
- `refine_totals.csv` – aggregated total ingredients and total dien from +0 to target level

## Google Sheets import

Upload each CSV into Google Sheets, or create one workbook and import each CSV into its own tab.

Recommended tabs:
- `Items`
- `RefineSteps`
- `RefineIngredients`
- `RefineTotals`

## Expected adjustments you may need to make

Because this is a scaffold, the most likely places to tweak are:
- `selectors.py` – CSS/text selectors
- `scraper.py` – if the modal behavior is slightly different
- `config.py` – base URL, category list, retry timings

## Suggested workflow

1. Start with one category, such as `rian`
2. Run in headed mode
3. Open the browser devtools if needed
4. Adjust selectors until one full item works
5. Run the full category scrape
6. Expand to other tribes/categories

## Important note

If the site is backed by hidden JSON/XHR APIs, that would be even better than browser clicking. In that case, you can replace most of the Playwright extraction with direct HTTP requests. This scaffold is built for the safer assumption that UI automation is needed.
