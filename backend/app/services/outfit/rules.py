from dataclasses import dataclass, field
from enum import Enum


class ClothingGroup(str, Enum):
    TOP = "top"
    BOTTOM = "bottom"
    DRESS = "dress"
    FOOTWEAR = "footwear"
    OUTERWEAR = "outerwear"
    ACCESSORY = "accessory"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class NormalizedItem:
    category: str
    color: str | None
    style: str | None
    group: ClothingGroup


@dataclass(frozen=True)
class OutfitSuggestion:
    query: str
    category: str
    label: str


@dataclass
class OutfitState:
    items: list[NormalizedItem]
    tops: list[NormalizedItem] = field(default_factory=list)
    bottoms: list[NormalizedItem] = field(default_factory=list)
    dresses: list[NormalizedItem] = field(default_factory=list)
    footwear: list[NormalizedItem] = field(default_factory=list)
    outerwear: list[NormalizedItem] = field(default_factory=list)
    accessories: list[NormalizedItem] = field(default_factory=list)
    unknown_items: list[NormalizedItem] = field(default_factory=list)

    @property
    def present_groups(self) -> set[ClothingGroup]:
        return {item.group for item in self.items}

    @property
    def has_dress(self) -> bool:
        return bool(self.dresses)

    @property
    def multiple_tops(self) -> bool:
        return len(self.tops) > 1

    @property
    def is_core_complete(self) -> bool:
        if self.has_dress:
            return bool(self.dresses) and bool(self.footwear)
        return bool(self.tops) and bool(self.bottoms) and bool(self.footwear)

    @property
    def primary_top(self) -> NormalizedItem | None:
        return self.tops[0] if self.tops else None

    @property
    def primary_bottom(self) -> NormalizedItem | None:
        return self.bottoms[0] if self.bottoms else None

    @property
    def primary_dress(self) -> NormalizedItem | None:
        return self.dresses[0] if self.dresses else None


_TOP_CATEGORIES = frozenset({"shirt", "t-shirt", "tshirt", "tee", "top", "blouse"})
_BOTTOM_CATEGORIES = frozenset(
    {"jeans", "pants", "trousers", "chinos", "shorts", "bottom", "bottomwear"}
)
_DRESS_CATEGORIES = frozenset({"dress", "gown"})
_FOOTWEAR_CATEGORIES = frozenset(
    {
        "sneakers",
        "shoes",
        "footwear",
        "boots",
        "sandals",
        "loafers",
        "heels",
        "formal shoes",
        "formal-shoes",
    }
)
_OUTERWEAR_CATEGORIES = frozenset(
    {"jacket", "blazer", "hoodie", "cardigan", "coat", "outerwear"}
)
_ACCESSORY_CATEGORIES = frozenset(
    {"watch", "belt", "bag", "handbag", "clutch", "sunglasses", "accessory"}
)

_OCCASION_ALIASES = {
    "casual outing": "casual",
    "everyday": "casual",
    "office": "work",
    "business": "work",
    "formal event": "formal",
    "date night": "date",
}

_CORE_GROUPS = frozenset(
    {ClothingGroup.TOP, ClothingGroup.BOTTOM, ClothingGroup.FOOTWEAR, ClothingGroup.DRESS}
)


def _normalize_token(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip().lower()
    return stripped or None


def normalize_occasion(occasion: str | None) -> str:
    normalized = _normalize_token(occasion)
    if normalized is None:
        return "casual"
    return _OCCASION_ALIASES.get(normalized, normalized)


def classify_category(category: str | None) -> ClothingGroup:
    normalized = _normalize_token(category)
    if normalized is None:
        return ClothingGroup.UNKNOWN

    if normalized in _TOP_CATEGORIES:
        return ClothingGroup.TOP
    if normalized in _BOTTOM_CATEGORIES:
        return ClothingGroup.BOTTOM
    if normalized in _DRESS_CATEGORIES:
        return ClothingGroup.DRESS
    if normalized in _FOOTWEAR_CATEGORIES:
        return ClothingGroup.FOOTWEAR
    if normalized in _OUTERWEAR_CATEGORIES:
        return ClothingGroup.OUTERWEAR
    if normalized in _ACCESSORY_CATEGORIES:
        return ClothingGroup.ACCESSORY
    return ClothingGroup.UNKNOWN


def normalize_item(
    *,
    category: str | None,
    color: str | None,
    style: str | None,
) -> NormalizedItem:
    normalized_category = _normalize_token(category) or "item"
    return NormalizedItem(
        category=normalized_category,
        color=_normalize_token(color),
        style=_normalize_token(style),
        group=classify_category(category),
    )


def analyze_outfit_state(items: list[NormalizedItem]) -> OutfitState:
    state = OutfitState(items=items)
    for item in items:
        if item.group == ClothingGroup.TOP:
            state.tops.append(item)
        elif item.group == ClothingGroup.BOTTOM:
            state.bottoms.append(item)
        elif item.group == ClothingGroup.DRESS:
            state.dresses.append(item)
        elif item.group == ClothingGroup.FOOTWEAR:
            state.footwear.append(item)
        elif item.group == ClothingGroup.OUTERWEAR:
            state.outerwear.append(item)
        elif item.group == ClothingGroup.ACCESSORY:
            state.accessories.append(item)
        else:
            state.unknown_items.append(item)
    return state


def _display_category(category: str) -> str:
    return category.replace("-", " ")


def _item_label(item: NormalizedItem) -> str:
    parts: list[str] = []
    if item.color:
        parts.append(item.color)
    parts.append(_display_category(item.category))
    return " ".join(parts)


def _format_item_list(items: list[NormalizedItem]) -> str:
    labels = [_item_label(item) for item in items]
    if not labels:
        return "outfit"
    if len(labels) == 1:
        return labels[0]
    if len(labels) == 2:
        return f"{labels[0]} and {labels[1]}"
    return ", ".join(labels[:-1]) + f", and {labels[-1]}"


def _occasion_phrase(occasion: str) -> str:
    if occasion == "casual":
        return "a casual outing"
    if occasion == "formal":
        return "a formal occasion"
    if occasion == "work":
        return "work"
    if occasion == "party":
        return "a party"
    if occasion == "date":
        return "a date"
    return f"a {occasion} occasion"


def _occasion_descriptor(occasion: str) -> str:
    if occasion == "casual":
        return "casual"
    if occasion == "formal":
        return "formal"
    if occasion == "work":
        return "work"
    if occasion == "party":
        return "party"
    if occasion == "date":
        return "date"
    return occasion


def _is_formal_context(occasion: str, item: NormalizedItem | None = None) -> bool:
    style = item.style if item else None
    return occasion in {"formal", "work"} or style == "formal"


def _is_party_context(occasion: str, item: NormalizedItem | None = None) -> bool:
    style = item.style if item else None
    return occasion == "party" or style == "party"


def _suggest_bottom(
    state: OutfitState,
    occasion: str,
) -> OutfitSuggestion:
    top = state.primary_top
    if occasion == "date":
        return OutfitSuggestion(
            query="dark slim jeans",
            category="bottomwear",
            label="dark slim jeans",
        )
    if _is_formal_context(occasion, top):
        return OutfitSuggestion(
            query="tailored trousers",
            category="bottomwear",
            label="tailored trousers",
        )
    if _is_party_context(occasion, top):
        return OutfitSuggestion(
            query="dark slim fit jeans",
            category="bottomwear",
            label="dark slim fit jeans",
        )

    color = top.color if top else None
    color_map = {
        "blue": ("beige chinos", "beige chinos"),
        "black": ("grey chinos", "grey chinos"),
        "white": ("navy chinos", "navy chinos"),
    }
    query, label = color_map.get(color, ("beige chinos", "beige chinos"))
    return OutfitSuggestion(query=query, category="bottomwear", label=label)


def _suggest_top(
    state: OutfitState,
    occasion: str,
) -> OutfitSuggestion:
    bottom = state.primary_bottom
    if _is_formal_context(occasion, bottom):
        return OutfitSuggestion(
            query="crisp white shirt",
            category="topwear",
            label="a crisp white shirt",
        )

    if bottom and bottom.category == "jeans":
        if bottom.color == "black":
            return OutfitSuggestion(
                query="white t-shirt",
                category="topwear",
                label="a white t-shirt",
            )
        return OutfitSuggestion(
            query="white t-shirt",
            category="topwear",
            label="a white t-shirt",
        )

    return OutfitSuggestion(
        query="casual shirt",
        category="topwear",
        label="a casual shirt",
    )


def _suggest_footwear(
    state: OutfitState,
    occasion: str,
) -> OutfitSuggestion:
    anchor = state.primary_top or state.primary_dress or state.primary_bottom
    if state.has_dress and occasion in {"formal", "work", "party"}:
        return OutfitSuggestion(
            query="heeled formal shoes",
            category="footwear",
            label="heeled formal shoes",
        )
    if state.has_dress:
        return OutfitSuggestion(
            query="comfortable sandals",
            category="footwear",
            label="comfortable sandals",
        )
    if occasion == "date":
        return OutfitSuggestion(
            query="stylish casual shoes",
            category="footwear",
            label="stylish casual shoes",
        )
    if _is_formal_context(occasion, anchor):
        top = state.primary_top
        if top and top.color == "white":
            return OutfitSuggestion(
                query="brown formal shoes",
                category="footwear",
                label="brown formal shoes",
            )
        return OutfitSuggestion(
            query="leather formal shoes",
            category="footwear",
            label="leather formal shoes",
        )
    if _is_party_context(occasion, anchor):
        return OutfitSuggestion(
            query="stylish casual shoes",
            category="footwear",
            label="stylish casual shoes",
        )
    return OutfitSuggestion(
        query="white sneakers",
        category="footwear",
        label="white sneakers",
    )


def _suggest_optional_accessory(
    state: OutfitState,
    occasion: str,
) -> OutfitSuggestion | None:
    if state.accessories:
        return None

    if state.has_dress and occasion in {"formal", "work", "party"}:
        return OutfitSuggestion(
            query="statement clutch bag",
            category="accessories",
            label="a statement clutch bag",
        )
    if occasion == "date":
        return OutfitSuggestion(
            query="subtle leather belt",
            category="accessories",
            label="a subtle leather belt",
        )
    if occasion in {"formal", "work"}:
        return OutfitSuggestion(
            query="leather belt",
            category="accessories",
            label="a leather belt",
        )
    return OutfitSuggestion(
        query="minimalist watch",
        category="accessories",
        label="a minimalist watch",
    )


def _suggest_optional_outerwear(
    state: OutfitState,
    occasion: str,
) -> OutfitSuggestion | None:
    if state.outerwear:
        return None
    if occasion not in {"casual", "date"}:
        return None
    return OutfitSuggestion(
        query="lightweight cardigan",
        category="outerwear",
        label="a lightweight cardigan",
    )


def _suggest_unknown_core_piece(
    occasion: str,
    *,
    need_top: bool,
    need_bottom: bool,
    need_footwear: bool,
) -> list[OutfitSuggestion]:
    suggestions: list[OutfitSuggestion] = []
    if need_top:
        suggestions.append(
            OutfitSuggestion(
                query="casual top",
                category="topwear",
                label="a casual top",
            )
        )
    if need_bottom:
        suggestions.append(
            OutfitSuggestion(
                query="neutral bottomwear",
                category="bottomwear",
                label="neutral bottomwear",
            )
        )
    if need_footwear:
        suggestions.append(
            OutfitSuggestion(
                query="versatile sneakers",
                category="footwear",
                label="versatile sneakers",
            )
        )
    return suggestions


def _dedupe_suggestions(suggestions: list[OutfitSuggestion]) -> list[OutfitSuggestion]:
    seen_categories: set[str] = set()
    unique: list[OutfitSuggestion] = []
    for suggestion in suggestions:
        if suggestion.category in seen_categories:
            continue
        seen_categories.add(suggestion.category)
        unique.append(suggestion)
    return unique


def build_missing_suggestions(
    state: OutfitState,
    occasion: str,
) -> list[OutfitSuggestion]:
    if (
        len(state.items) == 1
        and state.unknown_items
        and not state.present_groups & _CORE_GROUPS
    ):
        return _suggest_unknown_core_piece(
            occasion,
            need_top=True,
            need_bottom=True,
            need_footwear=True,
        )

    suggestions: list[OutfitSuggestion] = []

    if state.has_dress:
        if not state.footwear:
            suggestions.append(_suggest_footwear(state, occasion))
            if occasion in {"formal", "work", "party"}:
                accessory = _suggest_optional_accessory(state, occasion)
                if accessory:
                    suggestions.append(accessory)
            else:
                outerwear = _suggest_optional_outerwear(state, occasion)
                if outerwear:
                    suggestions.append(outerwear)
            return _dedupe_suggestions(suggestions)

        accessory = _suggest_optional_accessory(state, occasion)
        if accessory:
            suggestions.append(accessory)
        return _dedupe_suggestions(suggestions)

    has_top = bool(state.tops)
    has_bottom = bool(state.bottoms)
    has_footwear = bool(state.footwear)

    if not has_top:
        suggestions.append(_suggest_top(state, occasion))
    if not has_bottom:
        suggestions.append(_suggest_bottom(state, occasion))
    if not has_footwear:
        suggestions.append(_suggest_footwear(state, occasion))

    if state.is_core_complete:
        suggestions = []
        accessory = _suggest_optional_accessory(state, occasion)
        if accessory:
            suggestions.append(accessory)
        return suggestions

    if has_top and has_bottom and not has_footwear:
        accessory = _suggest_optional_accessory(state, occasion)
        if accessory:
            suggestions.append(accessory)
    elif has_top and has_footwear and not has_bottom:
        accessory = _suggest_optional_accessory(state, occasion)
        if accessory:
            suggestions.append(accessory)

    return _dedupe_suggestions(suggestions)


def _join_labels(suggestions: list[OutfitSuggestion]) -> str:
    if not suggestions:
        return ""
    if len(suggestions) == 1:
        return suggestions[0].label
    joined = ", ".join(suggestion.label for suggestion in suggestions[:-1])
    return f"{joined}, and {suggestions[-1].label}"


def build_recommendation_text(
    item: NormalizedItem,
    occasion: str,
    suggestions: list[OutfitSuggestion],
) -> str:
    occasion_text = _occasion_phrase(occasion)
    anchor = _item_label(item)

    if not suggestions:
        return f"For {occasion_text}, your {anchor} is a versatile starting point."

    if len(suggestions) == 1:
        return (
            f"For {occasion_text}, pair your {anchor} with {suggestions[0].label}."
        )

    joined = _join_labels(suggestions)
    return f"For {occasion_text}, pair your {anchor} with {joined}."


def build_multi_item_recommendation_text(
    state: OutfitState,
    occasion: str,
    suggestions: list[OutfitSuggestion],
) -> str:
    if len(state.items) == 1:
        return build_recommendation_text(state.items[0], occasion, suggestions)

    occasion_descriptor = _occasion_descriptor(occasion)
    core_items = [
        item
        for item in state.items
        if item.group in _CORE_GROUPS or item.group == ClothingGroup.OUTERWEAR
    ]
    items_text = _format_item_list(core_items or state.items)

    if state.multiple_tops and state.bottoms:
        suggestion_text = _join_labels(suggestions)
        if suggestion_text:
            return (
                "You have multiple top options. Use one top with your "
                f"{_format_item_list(state.bottoms)} and complete the outfit with "
                f"{suggestion_text}."
            )
        return (
            "You have multiple top options. Use one top with your "
            f"{_format_item_list(state.bottoms)} for a coordinated look."
        )

    if state.is_core_complete:
        if suggestions:
            return (
                f"Your {items_text} already make a complete {occasion_descriptor} "
                f"outfit. Consider adding {suggestions[0].label} for a finishing touch."
            )
        return (
            f"Your {items_text} already make a complete {occasion_descriptor} "
            "outfit."
        )

    if not suggestions:
        return (
            f"Your {items_text} is a strong {occasion_descriptor} starting point."
        )

    suggestion_text = _join_labels(suggestions)
    if len(state.items) >= 2:
        return (
            f"Your {items_text} make a strong {occasion_descriptor} base. "
            f"Pair them with {suggestion_text} for a complete look."
        )

    occasion_text = _occasion_phrase(occasion)
    return (
        f"For {occasion_text}, pair your {items_text} with {suggestion_text}."
    )


def build_suggestions(
    item: NormalizedItem,
    occasion: str,
) -> list[OutfitSuggestion]:
    """Backward-compatible single-item entry point."""
    state = analyze_outfit_state([item])
    return build_missing_suggestions(state, occasion)


def build_outfit_plan(
    items: list[NormalizedItem],
    occasion: str,
) -> tuple[list[OutfitSuggestion], str]:
    state = analyze_outfit_state(items)
    suggestions = build_missing_suggestions(state, occasion)
    recommendation = build_multi_item_recommendation_text(state, occasion, suggestions)
    return suggestions, recommendation
