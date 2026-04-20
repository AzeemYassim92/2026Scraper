from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class ItemRecord:
    category: str
    item_name: str
    item_slug: str
    tribe: Optional[str] = None
    kind: Optional[str] = None
    level: Optional[int] = None
    description: Optional[str] = None
    durability: Optional[int] = None
    size: Optional[str] = None
    stack_size: Optional[int] = None
    cost_dien: Optional[int] = None
    sell_dien: Optional[int] = None
    repair_dien: Optional[int] = None
    attack: Optional[str] = None
    defense: Optional[str] = None


@dataclass(slots=True)
class RefineStepRecord:
    category: str
    item_name: str
    item_slug: str
    from_plus: int
    to_plus: int
    success_percent: Optional[float]
    dien_cost: Optional[int]
    refine_npc: Optional[str] = None


@dataclass(slots=True)
class RefineIngredientRecord:
    category: str
    item_name: str
    item_slug: str
    from_plus: int
    to_plus: int
    ingredient_name: str
    ingredient_qty: Optional[int]


@dataclass(slots=True)
class RefineTotalRecord:
    category: str
    item_name: str
    item_slug: str
    target_plus: int
    total_dien_cost: int
    ingredient_name: str
    total_ingredient_qty: int
