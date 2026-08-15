"""Seed data for global fashion brand size charts.

Measurements are body-fit ranges in centimeters based on public brand size guides.
"""

from __future__ import annotations

from typing import Any

SizeRow = dict[str, Any]


def _tops(gender: str, rows: list[tuple]) -> list[SizeRow]:
    return [
        {
            "gender": gender,
            "category": "tops",
            "size_label": size,
            "chest_cm_min": chest_min,
            "chest_cm_max": chest_max,
            "waist_cm_min": waist_min,
            "waist_cm_max": waist_max,
        }
        for size, chest_min, chest_max, waist_min, waist_max in rows
    ]


def _bottoms(gender: str, rows: list[tuple]) -> list[SizeRow]:
    return [
        {
            "gender": gender,
            "category": "bottoms",
            "size_label": size,
            "waist_cm_min": waist_min,
            "waist_cm_max": waist_max,
            "hip_cm_min": hip_min,
            "hip_cm_max": hip_max,
            "inseam_cm_min": inseam_min,
            "inseam_cm_max": inseam_max,
        }
        for size, waist_min, waist_max, hip_min, hip_max, inseam_min, inseam_max in rows
    ]


def _dresses(rows: list[tuple]) -> list[SizeRow]:
    return [
        {
            "gender": "women",
            "category": "dresses",
            "size_label": size,
            "chest_cm_min": chest_min,
            "chest_cm_max": chest_max,
            "waist_cm_min": waist_min,
            "waist_cm_max": waist_max,
            "hip_cm_min": hip_min,
            "hip_cm_max": hip_max,
        }
        for size, chest_min, chest_max, waist_min, waist_max, hip_min, hip_max in rows
    ]


MEN_TOPS_STANDARD = [
    ("XS", 84, 88, 70, 74),
    ("S", 88, 92, 74, 78),
    ("M", 96, 100, 80, 84),
    ("L", 104, 108, 88, 92),
    ("XL", 112, 116, 96, 100),
    ("XXL", 120, 124, 104, 108),
]

MEN_TOPS_SMALL = [
    ("XS", 80, 84, 66, 70),
    ("S", 84, 88, 70, 74),
    ("M", 92, 96, 76, 80),
    ("L", 100, 104, 84, 88),
    ("XL", 108, 112, 92, 96),
    ("XXL", 116, 120, 100, 104),
]

MEN_TOPS_LARGE = [
    ("XS", 88, 92, 74, 78),
    ("S", 92, 96, 78, 82),
    ("M", 100, 104, 84, 88),
    ("L", 108, 112, 92, 96),
    ("XL", 116, 120, 100, 104),
    ("XXL", 124, 128, 108, 112),
]

WOMEN_TOPS_STANDARD = [
    ("XS", 78, 82, 60, 64),
    ("S", 82, 86, 64, 68),
    ("M", 88, 92, 70, 74),
    ("L", 96, 100, 78, 82),
    ("XL", 104, 108, 86, 90),
]

WOMEN_TOPS_SMALL = [
    ("XS", 74, 78, 56, 60),
    ("S", 78, 82, 60, 64),
    ("M", 84, 88, 66, 70),
    ("L", 92, 96, 74, 78),
    ("XL", 100, 104, 82, 86),
]

WOMEN_TOPS_LARGE = [
    ("XS", 82, 86, 64, 68),
    ("S", 86, 90, 68, 72),
    ("M", 92, 96, 74, 78),
    ("L", 100, 104, 82, 86),
    ("XL", 108, 112, 90, 94),
]

MEN_BOTTOMS_STANDARD = [
    ("28", 71, 74, 88, 91, 76, 79),
    ("30", 76, 79, 92, 95, 78, 81),
    ("32", 81, 84, 96, 99, 80, 83),
    ("34", 86, 89, 100, 103, 82, 85),
    ("36", 91, 94, 104, 107, 82, 85),
]

WOMEN_BOTTOMS_STANDARD = [
    ("26", 64, 67, 88, 91, 74, 77),
    ("28", 69, 72, 92, 95, 76, 79),
    ("30", 74, 77, 96, 99, 78, 81),
    ("32", 79, 82, 100, 103, 80, 83),
    ("34", 84, 87, 104, 107, 80, 83),
]

WOMEN_DRESSES_STANDARD = [
    ("XS", 78, 82, 60, 64, 84, 88),
    ("S", 82, 86, 64, 68, 88, 92),
    ("M", 88, 92, 70, 74, 94, 98),
    ("L", 96, 100, 78, 82, 102, 106),
    ("XL", 104, 108, 86, 90, 110, 114),
]


def _brand(
    name: str,
    slug: str,
    *,
    region: str = "GLOBAL",
    fit_tendency: str = "true_to_size",
    origin_country: str | None = None,
    men_tops: list[tuple] | None = None,
    women_tops: list[tuple] | None = None,
    men_bottoms: list[tuple] | None = None,
    women_bottoms: list[tuple] | None = None,
    women_dresses: list[tuple] | None = None,
) -> dict[str, Any]:
    entries: list[SizeRow] = []
    if men_tops:
        entries.extend(_tops("men", men_tops))
    if women_tops:
        entries.extend(_tops("women", women_tops))
    if men_bottoms:
        entries.extend(_bottoms("men", men_bottoms))
    if women_bottoms:
        entries.extend(_bottoms("women", women_bottoms))
    if women_dresses:
        entries.extend(_dresses(women_dresses))
    return {
        "name": name,
        "slug": slug,
        "region": region,
        "fit_tendency": fit_tendency,
        "origin_country": origin_country,
        "size_entries": entries,
    }


BRAND_SIZE_SEED_DATA: list[dict[str, Any]] = [
    _brand("Zara", "zara", region="EU", fit_tendency="runs_small", origin_country="Spain", men_tops=MEN_TOPS_SMALL, women_tops=WOMEN_TOPS_SMALL, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("H&M", "hm", region="EU", fit_tendency="true_to_size", origin_country="Sweden", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Nike", "nike", region="US", fit_tendency="true_to_size", origin_country="USA", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Adidas", "adidas", region="EU", fit_tendency="true_to_size", origin_country="Germany", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Uniqlo", "uniqlo", region="ASIA", fit_tendency="runs_small", origin_country="Japan", men_tops=MEN_TOPS_SMALL, women_tops=WOMEN_TOPS_SMALL),
    _brand("Levi's", "levis", region="US", fit_tendency="true_to_size", origin_country="USA", men_tops=MEN_TOPS_STANDARD, men_bottoms=MEN_BOTTOMS_STANDARD, women_bottoms=WOMEN_BOTTOMS_STANDARD),
    _brand("Mango", "mango", region="EU", fit_tendency="runs_small", origin_country="Spain", women_tops=WOMEN_TOPS_SMALL, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Puma", "puma", region="EU", fit_tendency="true_to_size", origin_country="Germany", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Reebok", "reebok", region="US", fit_tendency="true_to_size", origin_country="USA", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Gap", "gap", region="US", fit_tendency="runs_large", origin_country="USA", men_tops=MEN_TOPS_LARGE, women_tops=WOMEN_TOPS_LARGE),
    _brand("ASOS", "asos", region="UK", fit_tendency="true_to_size", origin_country="UK", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Calvin Klein", "calvin-klein", region="US", fit_tendency="true_to_size", origin_country="USA", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Tommy Hilfiger", "tommy-hilfiger", region="US", fit_tendency="true_to_size", origin_country="USA", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Forever 21", "forever-21", region="US", fit_tendency="runs_small", origin_country="USA", women_tops=WOMEN_TOPS_SMALL, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Shein", "shein", region="ASIA", fit_tendency="runs_small", origin_country="China", women_tops=WOMEN_TOPS_SMALL, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Roadster", "roadster", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("HRX", "hrx", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Dressberry", "dressberry", region="IN", fit_tendency="true_to_size", origin_country="India", women_tops=WOMEN_TOPS_STANDARD, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Highlander", "highlander", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD),
    _brand("WROGN", "wrogn", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD),
    _brand("U.S. Polo Assn.", "us-polo-assn", region="US", fit_tendency="runs_large", origin_country="USA", men_tops=MEN_TOPS_LARGE, women_tops=WOMEN_TOPS_LARGE),
    _brand("Allen Solly", "allen-solly", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Peter England", "peter-england", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD),
    _brand("Van Heusen", "van-heusen", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("BIBA", "biba", region="IN", fit_tendency="true_to_size", origin_country="India", women_tops=WOMEN_TOPS_STANDARD, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("AND", "and", region="IN", fit_tendency="true_to_size", origin_country="India", women_tops=WOMEN_TOPS_STANDARD, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Myntra Basics", "myntra-basics", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Ajio", "ajio", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Decathlon", "decathlon", region="EU", fit_tendency="true_to_size", origin_country="France", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("FabIndia", "fabindia", region="IN", fit_tendency="true_to_size", origin_country="India", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Marks & Spencer", "marks-and-spencer", region="UK", fit_tendency="true_to_size", origin_country="UK", men_tops=MEN_TOPS_STANDARD, women_tops=WOMEN_TOPS_STANDARD),
    _brand("Jack & Jones", "jack-and-jones", region="EU", fit_tendency="true_to_size", origin_country="Denmark", men_tops=MEN_TOPS_STANDARD),
    _brand("Only", "only", region="EU", fit_tendency="runs_small", origin_country="Denmark", women_tops=WOMEN_TOPS_SMALL),
    _brand("Vero Moda", "vero-moda", region="EU", fit_tendency="runs_small", origin_country="Denmark", women_tops=WOMEN_TOPS_SMALL, women_dresses=WOMEN_DRESSES_STANDARD),
    _brand("Under Armour", "under-armour", region="US", fit_tendency="runs_small", origin_country="USA", men_tops=MEN_TOPS_SMALL, women_tops=WOMEN_TOPS_SMALL),
    _brand("Columbia", "columbia", region="US", fit_tendency="runs_large", origin_country="USA", men_tops=MEN_TOPS_LARGE, women_tops=WOMEN_TOPS_LARGE),
]
