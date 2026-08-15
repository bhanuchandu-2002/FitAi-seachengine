import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal


@dataclass(frozen=True)
class DeliveryArea:
    name: str
    branch_type: str
    block: str
    division: str
    district: str
    state: str


@dataclass(frozen=True)
class DeliveryCheckResult:
    pincode: str
    serviceable: bool
    locality: str
    block: str
    division: str
    district: str
    state: str
    city: str
    areas: tuple[DeliveryArea, ...]
    cod_available: bool
    express_available: bool
    standard_days_min: int
    standard_days_max: int
    express_days_min: int
    express_days_max: int
    shipping_fee: float
    free_shipping_threshold: float
    message: str


@dataclass(frozen=True)
class PincodeLookupResult:
    status: Literal["found", "invalid", "unavailable"]
    areas: tuple[DeliveryArea, ...] = ()


_PINCODE_API_URL = "https://api.postalpincode.in/pincode/{pincode}"
_PINCODE_API_HEADERS = {"User-Agent": "FitAI/1.0 (pincode-lookup)"}

_BRANCH_PRIORITY = {
    "head post office": 0,
    "sub post office": 1,
    "branch post office": 2,
}

_METRO_CITIES = {
    "delhi",
    "new delhi",
    "central delhi",
    "south delhi",
    "north delhi",
    "east delhi",
    "west delhi",
    "mumbai",
    "bengaluru",
    "bangalore",
    "hyderabad",
    "chennai",
    "kolkata",
    "pune",
    "visakhapatnam",
    "ahmedabad",
    "gurugram",
    "gurgaon",
    "noida",
    "faridabad",
    "kochi",
    "ernakulam",
    "thiruvananthapuram",
    "jaipur",
    "lucknow",
    "chandigarh",
    "nagpur",
    "indore",
    "bhopal",
    "coimbatore",
    "patna",
    "guwahati",
    "bhubaneswar",
}

_TIER1_STATES = {
    "Delhi",
    "Maharashtra",
    "Karnataka",
    "Telangana",
    "Tamil Nadu",
    "West Bengal",
    "Gujarat",
    "Haryana",
    "Uttar Pradesh",
    "Rajasthan",
    "Punjab",
    "Andhra Pradesh",
    "Kerala",
}

_NORTHEAST_STATES = {
    "Arunachal Pradesh",
    "Assam",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Sikkim",
    "Tripura",
}


def _normalize_pincode(pincode: str) -> str:
    return "".join(ch for ch in pincode if ch.isdigit())


def _fetch_pincode_payload(pincode: str) -> list | None:
    request = urllib.request.Request(
        _PINCODE_API_URL.format(pincode=pincode),
        headers=_PINCODE_API_HEADERS,
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        payload = json.loads(response.read().decode())
    if not isinstance(payload, list):
        return None
    return payload


def _office_to_area(office: dict) -> DeliveryArea | None:
    name = str(office.get("Name") or "").strip()
    district = str(office.get("District") or office.get("Region") or "").strip()
    state = str(office.get("State") or "").strip()
    if not name or not district or not state:
        return None

    return DeliveryArea(
        name=name,
        branch_type=str(office.get("BranchType") or "Post Office").strip(),
        block=str(office.get("Block") or "").strip(),
        division=str(office.get("Division") or "").strip(),
        district=district,
        state=state,
    )


def _dedupe_areas(areas: list[DeliveryArea]) -> list[DeliveryArea]:
    seen: set[str] = set()
    unique: list[DeliveryArea] = []
    for area in areas:
        key = area.name.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(area)
    return unique


def _sort_areas(areas: list[DeliveryArea]) -> list[DeliveryArea]:
    return sorted(
        areas,
        key=lambda area: (
            _BRANCH_PRIORITY.get(area.branch_type.casefold(), 9),
            area.name.casefold(),
        ),
    )


def _pick_default_area(areas: list[DeliveryArea]) -> DeliveryArea:
    return _sort_areas(areas)[0]


def _parse_pincode_payload(payload: list) -> PincodeLookupResult:
    if not payload:
        return PincodeLookupResult(status="unavailable")

    entry = payload[0]
    status = entry.get("Status")
    if status == "Error":
        return PincodeLookupResult(status="invalid")

    if status != "Success":
        return PincodeLookupResult(status="unavailable")

    offices = entry.get("PostOffice") or []
    areas: list[DeliveryArea] = []
    for office in offices:
        if office.get("DeliveryStatus") not in {None, "Delivery"}:
            continue
        parsed = _office_to_area(office)
        if parsed is not None:
            areas.append(parsed)

    areas = _dedupe_areas(areas)
    if not areas:
        return PincodeLookupResult(status="invalid")

    return PincodeLookupResult(status="found", areas=tuple(_sort_areas(areas)))


@lru_cache(maxsize=2048)
def _lookup_pincode_location(pincode: str) -> PincodeLookupResult:
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            payload = _fetch_pincode_payload(pincode)
            if payload is None:
                return PincodeLookupResult(status="unavailable")
            return _parse_pincode_payload(payload)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError) as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(0.35)

    _ = last_error
    return PincodeLookupResult(status="unavailable")


def _estimate_delivery_days(district: str, state: str) -> tuple[int, int]:
    district_key = district.strip().lower()
    if district_key in _METRO_CITIES:
        return 2, 4

    if state in _TIER1_STATES:
        return 3, 5

    if state in _NORTHEAST_STATES or state in {"Jammu and Kashmir", "Ladakh", "Himachal Pradesh", "Uttarakhand"}:
        return 5, 8

    if state in {"Andaman and Nicobar Islands", "Lakshadweep"}:
        return 7, 12

    return 4, 7


def _format_area_label(area: DeliveryArea) -> str:
    parts = [area.name]
    if area.block and area.block.casefold() != area.name.casefold():
        parts.append(f"{area.block} Mandal")
    parts.append(area.district)
    parts.append(area.state)
    return " · ".join(parts)


def _unserviceable_result(pincode: str, *, message: str) -> DeliveryCheckResult:
    return DeliveryCheckResult(
        pincode=pincode,
        serviceable=False,
        locality="",
        block="",
        division="",
        district="",
        state="",
        city="",
        areas=(),
        cod_available=False,
        express_available=False,
        standard_days_min=0,
        standard_days_max=0,
        express_days_min=0,
        express_days_max=0,
        shipping_fee=0,
        free_shipping_threshold=499,
        message=message,
    )


def check_pincode_delivery(pincode: str, order_total: float = 0) -> DeliveryCheckResult:
    normalized = _normalize_pincode(pincode)
    if len(normalized) != 6:
        return _unserviceable_result(
            normalized,
            message="Enter a valid 6-digit Indian pincode.",
        )

    lookup = _lookup_pincode_location(normalized)
    if lookup.status == "invalid":
        return _unserviceable_result(
            normalized,
            message="This pincode was not found. Please check and try again.",
        )

    if lookup.status == "unavailable":
        return _unserviceable_result(
            normalized,
            message="Unable to verify pincode right now. Please try again in a moment.",
        )

    default_area = _pick_default_area(list(lookup.areas))
    min_days, max_days = _estimate_delivery_days(default_area.district, default_area.state)
    free_threshold = 499.0
    shipping_fee = 0.0 if order_total >= free_threshold else 49.0
    area_label = _format_area_label(default_area)

    return DeliveryCheckResult(
        pincode=normalized,
        serviceable=True,
        locality=default_area.name,
        block=default_area.block,
        division=default_area.division,
        district=default_area.district,
        state=default_area.state,
        city=default_area.district,
        areas=lookup.areas,
        cod_available=True,
        express_available=min_days <= 3,
        standard_days_min=min_days,
        standard_days_max=max_days,
        express_days_min=1,
        express_days_max=min(2, min_days),
        shipping_fee=shipping_fee,
        free_shipping_threshold=free_threshold,
        message=(
            f"Delivery to {area_label} in {min_days}-{max_days} business days."
            if order_total < free_threshold
            else f"Free delivery to {area_label} in {min_days}-{max_days} business days."
        ),
    )
