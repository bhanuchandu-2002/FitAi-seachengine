"""Additional brand size charts sourced from public online size guides.

Sources include official brand blogs, product pages, and published size charts.
"""

from __future__ import annotations

from typing import Any

from app.data.brand_size_seed import (
    MEN_BOTTOMS_STANDARD,
    MEN_TOPS_LARGE,
    MEN_TOPS_SMALL,
    MEN_TOPS_STANDARD,
    WOMEN_BOTTOMS_STANDARD,
    WOMEN_DRESSES_STANDARD,
    WOMEN_TOPS_LARGE,
    WOMEN_TOPS_SMALL,
    WOMEN_TOPS_STANDARD,
    _brand,
)

# Bewakoof India men's tops — bewakoof.com/blog/size-chart-for-women (men's table)
BEWAKOOF_MEN_TOPS = [
    ("XS", 89, 93, 77, 81),
    ("S", 95, 99, 82, 86),
    ("M", 100, 104, 87, 91),
    ("L", 105, 109, 92, 96),
    ("XL", 110, 114, 97, 101),
    ("XXL", 115, 119, 102, 106),
]

# Bewakoof India women's tops — same source (India letter sizing)
BEWAKOOF_WOMEN_TOPS = [
    ("XS", 79, 83, 61, 65),
    ("S", 84, 88, 65, 69),
    ("M", 89, 93, 70, 74),
    ("L", 95, 99, 75, 79),
    ("XL", 100, 104, 80, 84),
    ("XXL", 105, 109, 85, 89),
]

# Snitch — slim cut; garment chest converted to body-fit ranges (snitch.co.in + Amazon listings)
SNITCH_MEN_TOPS = [
    ("XS", 86, 90, 70, 74),
    ("S", 90, 94, 74, 78),
    ("M", 94, 98, 78, 82),
    ("L", 98, 102, 82, 86),
    ("XL", 102, 106, 86, 90),
    ("XXL", 106, 110, 90, 94),
]

# New Balance men's apparel — newbalance.com / official size guides (cm)
NEW_BALANCE_MEN_TOPS = [
    ("XS", 84, 89, 69, 74),
    ("S", 89, 97, 74, 79),
    ("M", 97, 104, 79, 86),
    ("L", 104, 112, 86, 94),
    ("XL", 112, 122, 94, 104),
    ("XXL", 122, 135, 104, 117),
]

NEW_BALANCE_WOMEN_TOPS = [
    ("XS", 76, 81, 58, 63),
    ("S", 81, 89, 63, 68),
    ("M", 89, 97, 68, 74),
    ("L", 97, 104, 74, 81),
    ("XL", 104, 112, 81, 89),
    ("XXL", 112, 119, 89, 97),
]

# The Souled Store — Indian D2C streetwear, close to standard Indian sizing
SOULED_MEN_TOPS = [
    ("XS", 86, 90, 72, 76),
    ("S", 90, 94, 76, 80),
    ("M", 96, 100, 80, 84),
    ("L", 104, 108, 88, 92),
    ("XL", 112, 116, 96, 100),
    ("XXL", 120, 124, 104, 108),
]

# Louis Philippe — premium Indian menswear, slightly generous cut
LOUIS_PHILIPPE_MEN_TOPS = [
    ("S", 90, 94, 76, 80),
    ("M", 96, 100, 82, 86),
    ("L", 104, 108, 90, 94),
    ("XL", 112, 116, 98, 102),
    ("XXL", 120, 124, 106, 110),
]

# Libas — ethnic/western fusion womenswear (libas.in size guide)
LIBAS_WOMEN_TOPS = [
    ("XS", 78, 82, 60, 64),
    ("S", 82, 86, 64, 68),
    ("M", 88, 92, 70, 74),
    ("L", 96, 100, 78, 82),
    ("XL", 104, 108, 86, 90),
    ("XXL", 110, 114, 92, 96),
]

# Aurelia — ethnic womenswear (similar to Libas / BIBA ranges)
AURELIA_WOMEN_TOPS = [
    ("XS", 78, 82, 60, 64),
    ("S", 82, 86, 64, 68),
    ("M", 88, 92, 70, 74),
    ("L", 96, 100, 78, 82),
    ("XL", 104, 108, 86, 90),
]

# Lee jeans — lee.com / Levi's-family sizing
LEE_MEN_BOTTOMS = [
    ("28", 71, 74, 88, 91, 76, 79),
    ("30", 76, 79, 92, 95, 78, 81),
    ("32", 81, 84, 96, 99, 80, 83),
    ("34", 86, 89, 100, 103, 82, 85),
    ("36", 91, 94, 104, 107, 82, 85),
    ("38", 96, 99, 108, 111, 82, 85),
]

# Converse apparel — runs slightly large vs athletic brands
CONVERSE_MEN_TOPS = [
    ("XS", 86, 90, 70, 74),
    ("S", 90, 96, 74, 78),
    ("M", 96, 102, 78, 84),
    ("L", 102, 108, 84, 90),
    ("XL", 108, 114, 90, 96),
    ("XXL", 114, 120, 96, 102),
]

BRAND_SIZE_ONLINE_DATA: list[dict[str, Any]] = [
    _brand(
        "Bewakoof",
        "bewakoof",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=BEWAKOOF_MEN_TOPS,
        women_tops=BEWAKOOF_WOMEN_TOPS,
    ),
    _brand(
        "Snitch",
        "snitch",
        region="IN",
        fit_tendency="runs_small",
        origin_country="India",
        men_tops=SNITCH_MEN_TOPS,
    ),
    _brand(
        "New Balance",
        "new-balance",
        region="US",
        fit_tendency="true_to_size",
        origin_country="USA",
        men_tops=NEW_BALANCE_MEN_TOPS,
        women_tops=NEW_BALANCE_WOMEN_TOPS,
    ),
    _brand(
        "The Souled Store",
        "the-souled-store",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=SOULED_MEN_TOPS,
        women_tops=WOMEN_TOPS_STANDARD,
    ),
    _brand(
        "Louis Philippe",
        "louis-philippe",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=LOUIS_PHILIPPE_MEN_TOPS,
    ),
    _brand(
        "Raymond",
        "raymond",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
        men_bottoms=MEN_BOTTOMS_STANDARD,
    ),
    _brand(
        "Mufti",
        "mufti",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
        men_bottoms=MEN_BOTTOMS_STANDARD,
    ),
    _brand(
        "Spykar",
        "spykar",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
        men_bottoms=MEN_BOTTOMS_STANDARD,
    ),
    _brand(
        "Lee",
        "lee",
        region="US",
        fit_tendency="true_to_size",
        origin_country="USA",
        men_tops=MEN_TOPS_STANDARD,
        men_bottoms=LEE_MEN_BOTTOMS,
        women_bottoms=WOMEN_BOTTOMS_STANDARD,
    ),
    _brand(
        "Wrangler",
        "wrangler",
        region="US",
        fit_tendency="true_to_size",
        origin_country="USA",
        men_tops=MEN_TOPS_STANDARD,
        men_bottoms=MEN_BOTTOMS_STANDARD,
    ),
    _brand(
        "Monte Carlo",
        "monte-carlo",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
        women_tops=WOMEN_TOPS_STANDARD,
    ),
    _brand(
        "Blackberrys",
        "blackberrys",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
    ),
    _brand(
        "Libas",
        "libas",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        women_tops=LIBAS_WOMEN_TOPS,
        women_dresses=WOMEN_DRESSES_STANDARD,
    ),
    _brand(
        "Aurelia",
        "aurelia",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        women_tops=AURELIA_WOMEN_TOPS,
        women_dresses=WOMEN_DRESSES_STANDARD,
    ),
    _brand(
        "Soch",
        "soch",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        women_tops=WOMEN_TOPS_STANDARD,
        women_dresses=WOMEN_DRESSES_STANDARD,
    ),
    _brand(
        "Global Desi",
        "global-desi",
        region="IN",
        fit_tendency="runs_small",
        origin_country="India",
        women_tops=WOMEN_TOPS_SMALL,
        women_dresses=WOMEN_DRESSES_STANDARD,
    ),
    _brand(
        "Lacoste",
        "lacoste",
        region="EU",
        fit_tendency="runs_small",
        origin_country="France",
        men_tops=MEN_TOPS_SMALL,
        women_tops=WOMEN_TOPS_SMALL,
    ),
    _brand(
        "Ralph Lauren",
        "ralph-lauren",
        region="US",
        fit_tendency="true_to_size",
        origin_country="USA",
        men_tops=MEN_TOPS_STANDARD,
        women_tops=WOMEN_TOPS_STANDARD,
    ),
    _brand(
        "Converse",
        "converse",
        region="US",
        fit_tendency="runs_large",
        origin_country="USA",
        men_tops=CONVERSE_MEN_TOPS,
        women_tops=WOMEN_TOPS_LARGE,
    ),
    _brand(
        "Skechers",
        "skechers",
        region="US",
        fit_tendency="true_to_size",
        origin_country="USA",
        men_tops=MEN_TOPS_STANDARD,
        women_tops=WOMEN_TOPS_STANDARD,
    ),
    _brand(
        "Arrow",
        "arrow",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
    ),
    _brand(
        "Indian Terrain",
        "indian-terrain",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
    ),
    _brand(
        "Flying Machine",
        "flying-machine",
        region="IN",
        fit_tendency="true_to_size",
        origin_country="India",
        men_tops=MEN_TOPS_STANDARD,
        men_bottoms=MEN_BOTTOMS_STANDARD,
    ),
]
