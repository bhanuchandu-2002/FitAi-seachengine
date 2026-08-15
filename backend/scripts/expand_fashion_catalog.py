#!/usr/bin/env python3
"""Expand local catalog with fashion items and Unsplash images."""

from __future__ import annotations

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "products.json"

IMAGES = [
    "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1542272604-787c3835535d?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1483985988354-763728e1935b?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1469334031218-e382a71b716b?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1434389677669-e08b4cac3105?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1509631179647-0177331693ae?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1552374196-1ab2a1c593e8?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1617137968427-85924c800a22?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1618354691373-d851c5c3a990?w=600&h=750&fit=crop&q=80",
    "https://images.unsplash.com/photo-1624378515194-6bbdb73f2194?w=600&h=750&fit=crop&q=80",
]

NEW_PRODUCTS = [
    ("White Cotton Formal Shirt", "Crisp white shirt for office and smart casual.", "ClassicWeave", "tops", "shirts", "male", 1499),
    ("White Linen Shirt", "Breathable white linen shirt for summer.", "UrbanThread", "tops", "shirts", "male", 1799),
    ("White Oxford Shirt", "Classic white oxford collar shirt.", "CraftHaus", "tops", "shirts", "male", 1999),
    ("White Slim Fit Shirt", "Tailored white shirt with slim silhouette.", "MonoFit", "tops", "shirts", "male", 1699),
    ("White Party Shirt", "Satin-finish white shirt for evening wear.", "LuxeLane", "tops", "shirts", "male", 2299),
    ("White Casual Shirt", "Relaxed white shirt for everyday styling.", "StreetLane", "tops", "shirts", "male", 1299),
    ("White Embroidered Shirt", "Festive white shirt with subtle embroidery.", "SilkRoute", "tops", "shirts", "male", 2499),
    ("White Band Collar Shirt", "Minimal band collar white shirt.", "NovaStyle", "tops", "shirts", "male", 1599),
    ("White Shirt Dress", "Structured white shirt dress.", "SilkRoute", "tops", "dresses", "female", 2199),
    ("White Peplum Top", "White peplum top for brunch looks.", "LuxeLane", "tops", "tops", "female", 1399),
    ("White Blouse", "Flowy white blouse for workwear.", "ClassicWeave", "tops", "tops", "female", 1499),
    ("White Party Top", "Statement white top for night out.", "StreetLane", "tops", "tops", "female", 1299),
    ("White Kurta Shirt", "Fusion white kurta shirt.", "TerraCraft", "tops", "shirts", "unisex", 1899),
    ("Black Party Dress", "Midi black dress for evening events.", "LuxeLane", "dresses", "dresses", "female", 2999),
    ("Floral Maxi Dress", "Flowy floral dress for vacation.", "SilkRoute", "dresses", "dresses", "female", 2499),
    ("Ethnic Anarkali Set", "Embroidered anarkali for festive occasions.", "TerraCraft", "ethnic", "anarkali", "female", 3999),
    ("Men's Kurta Pajama", "Cotton kurta set for celebrations.", "TerraCraft", "ethnic", "kurta", "male", 2799),
    ("Sherwani Jacket", "Embellished sherwani for weddings.", "CraftHaus", "ethnic", "sherwani", "male", 8999),
    ("Lehenga Choli", "Sequin lehenga for wedding season.", "SilkRoute", "ethnic", "lehenga", "female", 12999),
    ("Saree Blouse Set", "Silk saree with designer blouse.", "LuxeLane", "ethnic", "saree", "female", 5999),
    ("Blue Denim Jeans", "Classic straight-fit denim.", "UrbanThread", "bottoms", "jeans", "male", 1999),
    ("Black Skinny Jeans", "Stretch skinny jeans.", "StreetLane", "bottoms", "jeans", "female", 1799),
    ("Formal Trousers", "Tailored formal trousers.", "ClassicWeave", "bottoms", "trousers", "male", 2199),
    ("Cargo Pants", "Utility cargo pants streetwear.", "MonoFit", "bottoms", "pants", "unisex", 1899),
    ("Pleated Midi Skirt", "Pleated skirt for office chic.", "SilkRoute", "bottoms", "skirts", "female", 1599),
    ("Running Sneakers", "Lightweight gym sneakers.", "MonoFit", "footwear", "sneakers", "unisex", 3499),
    ("White Leather Sneakers", "Minimal white sneakers.", "UrbanThread", "footwear", "sneakers", "unisex", 2999),
    ("Block Heel Sandals", "Party heel sandals.", "LuxeLane", "footwear", "heels", "female", 2499),
    ("Leather Loafers", "Formal leather loafers.", "CraftHaus", "footwear", "shoes", "male", 3299),
    ("Canvas Slip-ons", "Casual vacation slip-ons.", "StreetLane", "footwear", "shoes", "unisex", 1499),
    ("Quilted Bomber Jacket", "Streetwear bomber jacket.", "StreetLane", "outerwear", "jackets", "male", 3999),
    ("Denim Jacket", "Classic blue denim jacket.", "UrbanThread", "outerwear", "jackets", "unisex", 2799),
    ("Blazer", "Structured blazer for work.", "ClassicWeave", "outerwear", "blazers", "female", 4499),
    ("Puffer Vest", "Lightweight puffer vest.", "MonoFit", "outerwear", "vests", "unisex", 2299),
    ("Crossbody Bag", "Everyday crossbody bag.", "LuxeLane", "accessories", "bags", "female", 1999),
    ("Leather Belt", "Classic leather belt.", "CraftHaus", "accessories", "belts", "male", 999),
    ("Aviator Sunglasses", "UV protection aviators.", "StreetLane", "accessories", "sunglasses", "unisex", 1499),
    ("Silk Scarf", "Printed silk scarf.", "SilkRoute", "accessories", "scarves", "female", 1299),
    ("Sports Track Pants", "Moisture-wicking gym track pants.", "MonoFit", "bottoms", "track-pants", "unisex", 1599),
    ("Yoga Leggings", "High-waist yoga leggings.", "MonoFit", "bottoms", "leggings", "female", 1299),
    ("Swim Trunks", "Quick-dry beach swim trunks.", "UrbanThread", "bottoms", "swimwear", "male", 1199),
    ("Bikini Set", "Resort bikini set.", "LuxeLane", "swimwear", "bikini", "female", 1999),
    ("Hoodie", "Oversized fleece hoodie.", "StreetLane", "tops", "hoodies", "unisex", 2199),
    ("Crop Hoodie", "Cropped hoodie street style.", "NovaStyle", "tops", "hoodies", "female", 1799),
    ("Polo T-Shirt", "Pique polo for golf and brunch.", "ClassicWeave", "tops", "polos", "male", 1299),
    ("Graphic Tee", "Printed graphic t-shirt.", "StreetLane", "tops", "t-shirts", "unisex", 899),
    ("Tank Top", "Ribbed tank for gym.", "MonoFit", "tops", "tanks", "unisex", 699),
    ("Cardigan", "Soft knit cardigan lounge wear.", "SilkRoute", "tops", "cardigans", "female", 1899),
    ("Trench Coat", "Belted trench for monsoon.", "ClassicWeave", "outerwear", "coats", "female", 5499),
    ("Wool Sweater", "Cozy winter sweater.", "TerraCraft", "tops", "sweaters", "unisex", 2499),
]


def main() -> None:
    products = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    start_id = len(products) + 1

    for index, (title, desc, brand, category, subcategory, gender, price) in enumerate(NEW_PRODUCTS):
        pid = f"local-{start_id + index:03d}"
        products.append(
            {
                "title": title,
                "description": desc,
                "brand": brand,
                "category": category,
                "subcategory": subcategory,
                "gender": gender,
                "price": float(price),
                "currency": "INR",
                "rating": round(4.0 + (index % 8) / 10, 1),
                "review_count": 50 + (index * 17) % 400,
                "image_url": IMAGES[index % len(IMAGES)],
                "product_url": f"https://fitai.local/catalog/{pid}",
                "affiliate_url": None,
                "source_product_id": pid,
                "is_active": True,
            }
        )

    # Refresh images on original catalog items
    for index, product in enumerate(products[:30]):
        product["image_url"] = IMAGES[index % len(IMAGES)]

    DATA_PATH.write_text(json.dumps(products, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(products)} products to {DATA_PATH}")


if __name__ == "__main__":
    main()
