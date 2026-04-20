from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Iterable

import pandas as pd

from .models import (
    ItemRecord,
    RefineIngredientRecord,
    RefineStepRecord,
    RefineTotalRecord,
)


class CsvExporter:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(
        self,
        items: Iterable[ItemRecord],
        steps: Iterable[RefineStepRecord],
        ingredients: Iterable[RefineIngredientRecord],
        totals: Iterable[RefineTotalRecord],
    ) -> None:
        self._write_csv("items.csv", items)
        self._write_csv("refine_steps.csv", steps)
        self._write_csv("refine_ingredients.csv", ingredients)
        self._write_csv("refine_totals.csv", totals)

    def _write_csv(self, filename: str, rows: Iterable[object]) -> None:
        payload = [asdict(row) for row in rows]
        df = pd.DataFrame(payload)
        path = self.output_dir / filename
        df.to_csv(path, index=False)
        print(f"Wrote {path}")
