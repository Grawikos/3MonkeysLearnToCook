from collections.abc import Callable
from enum import Enum, auto
from dataclasses import dataclass
import random

class Color(Enum):
    BIALY = auto()
    ZOLTY = auto()
    POMARANCZOWY = auto()
    CZERWONY = auto()
    ZIELONY = auto()
    FIOLETOWY = auto()
    BRAZOWY = auto()


class IngredientCategory(Enum):
    OWOCE = auto()
    WARZYWA = auto()
    NABIAL = auto()
    PLYNY = auto()
    ORZECHY = auto()
    NASIONA = auto()
    ZBOZA = auto()
    SLODZIWA = auto()
    PRZYPRAWY = auto()
    ZIOLA = auto()
    SUSZONE_OWOCE = auto()


@dataclass
class Ingredient:
    name: str
    categories: tuple[IngredientCategory, ...]
    difficulty: Callable[[list["Ingredient"], list["Ingredient"]], float]  # available_ingredients, recipe_ingredients -> float 0.0 to 1.0
    possible_colors: tuple[Color, ...] = ()
    base_value: float = 1.0
    color: Color | None = None


# ---------------------------------------------------------------------
# DIFFICULTY HELPERS
# ---------------------------------------------------------------------

def color_ambiguity(
    ingredient: Ingredient,
    available: list[Ingredient],
    recipe: list[Ingredient],
) -> float:
    remaining = [
        item for item in available
        if item != ingredient and item not in recipe
    ]

    if not ingredient.possible_colors:
        return 0.0

    similar = sum(
        bool(set(ingredient.possible_colors) & set(item.possible_colors))
        for item in remaining
    )

    return min(1.0, similar / 4)


def category_ambiguity(
    ingredient: Ingredient,
    available: list[Ingredient],
    recipe: list[Ingredient],
) -> float:
    remaining = [
        item for item in available
        if item != ingredient and item not in recipe
    ]

    similar = sum(
        bool(set(ingredient.categories) & set(item.categories))
        for item in remaining
    )

    return min(1.0, similar / 4)


def fixed_difficulty(value: float):
    return lambda a, r: value

# Pary podobnych składników i siła kary (0.0–1.0)
SIMILARITY_GROUPS = [
    ({"pomarańcza", "sok pomarańczowy"}, 0.9),
    ({"mandarynka", "sok pomarańczowy"}, 0.7),
    ({"jabłko", "sok jabłkowy"}, 0.9),
    ({"marchew", "sok marchewkowy"}, 0.9),
    ({"orzechy ziemne", "masło orzechowe"}, 0.7),
    ({"banan", "jogurt waniliowy"}, 0.3),
    ({"śliwka", "suszone śliwki"}, 0.7),
]

def similarity_penalty(
    ingredient: Ingredient,
    available: list[Ingredient],
    recipe: list[Ingredient],
) -> float:
    penalty = 0.0

    for group, strength in SIMILARITY_GROUPS:
        if ingredient.name not in group:
            continue

        similar_available = [
            item for item in available
            if item.name in group and item.name != ingredient.name
        ]

        if not similar_available:
            continue

        # Podobny składnik jest już w recepturze
        if any(item in recipe for item in similar_available):
            penalty = max(penalty, strength)

        # Podobny składnik jest dostępny, ale nie wiadomo,
        # czy znajduje się w recepturze.
        else:
            penalty = max(penalty, strength * 0.5)

    return penalty


# ---------------------------------------------------------------------
# INGREDIENTS
# ---------------------------------------------------------------------

def create_ingredients() -> dict[str, Ingredient]:
    ingredients = {}

    def add(
        key: str,
        categories: tuple[IngredientCategory, ...],
        colors: tuple[Color, ...],
        base_value: float,
        difficulty: Callable | None = None,
    ):
        ingredient = Ingredient(
            name=key,
            categories=categories,
            difficulty=fixed_difficulty(0.1),
            possible_colors=colors,
            base_value=base_value,
        )

        if difficulty is not None:
            ingredient.difficulty = difficulty(ingredient)

        ingredients[key] = ingredient

    # Helpers bound to the ingredient being created
    def color_diff(base=0.2, factor=0.5):
        return lambda ingredient: (
            lambda a, r: min(
                1.0,
                base
                + factor * color_ambiguity(ingredient, a, r)
                + similarity_penalty(ingredient, a, r)
            )
        )


    def category_diff(base=0.2, factor=0.5):
        return lambda ingredient: (
            lambda a, r: min(
                1.0,
                base
                + factor * category_ambiguity(ingredient, a, r)
                + similarity_penalty(ingredient, a, r)
            )
        )
    def fixed(value):
        return lambda ingredient: (
            lambda a, r: min(
                1.0,
                value + similarity_penalty(ingredient, a, r)
            )
        )

    # OWOCE
    add("jabłko", (IngredientCategory.OWOCE,), (Color.CZERWONY, Color.ZIELONY, Color.ZOLTY), 70, color_diff())
    add("banan", (IngredientCategory.OWOCE,), (Color.ZOLTY,), 80, color_diff())
    add("gruszka", (IngredientCategory.OWOCE,), (Color.ZIELONY, Color.ZOLTY), 70, color_diff())
    add("pomarańcza", (IngredientCategory.OWOCE,), (Color.POMARANCZOWY,), 70, color_diff())
    add("mandarynka", (IngredientCategory.OWOCE,), (Color.POMARANCZOWY,), 60, color_diff())
    add("cytryna", (IngredientCategory.OWOCE,), (Color.ZOLTY,), 15, color_diff(0.1, 0.3))
    add("kiwi", (IngredientCategory.OWOCE,), (Color.ZIELONY,), 60, color_diff())
    add("winogrona", (IngredientCategory.OWOCE,), (Color.ZIELONY, Color.FIOLETOWY), 70, color_diff())
    add("śliwka", (IngredientCategory.OWOCE,), (Color.FIOLETOWY, Color.CZERWONY), 60, color_diff())
    add("brzoskwinia z puszki", (IngredientCategory.OWOCE,), (Color.POMARANCZOWY, Color.ZOLTY), 60, color_diff())

    # WARZYWA
    add("marchew", (IngredientCategory.WARZYWA,), (Color.POMARANCZOWY,), 50, color_diff())
    add("burak gotowany", (IngredientCategory.WARZYWA,), (Color.CZERWONY, Color.FIOLETOWY), 50, color_diff())
    add("szpinak", (IngredientCategory.WARZYWA,), (Color.ZIELONY,), 30, color_diff(0.1, 0.4))
    add("ogórek", (IngredientCategory.WARZYWA,), (Color.ZIELONY,), 50, color_diff())
    add("dynia gotowana", (IngredientCategory.WARZYWA,), (Color.POMARANCZOWY,), 60, color_diff())

    # NABIAŁ
    add("mleko", (IngredientCategory.NABIAL, IngredientCategory.PLYNY), (Color.BIALY,), 100, category_diff(0.2, 0.6))
    add("jogurt naturalny", (IngredientCategory.NABIAL,), (Color.BIALY,), 80, category_diff(0.3, 0.6))
    add("jogurt waniliowy", (IngredientCategory.NABIAL,), (Color.BIALY,), 80, category_diff(0.4, 0.5))
    add("kefir", (IngredientCategory.NABIAL, IngredientCategory.PLYNY), (Color.BIALY,), 100, category_diff(0.3, 0.6))
    add("maślanka", (IngredientCategory.NABIAL, IngredientCategory.PLYNY), (Color.BIALY,), 100, category_diff(0.3, 0.6))
    add("twaróg", (IngredientCategory.NABIAL,), (Color.BIALY,), 50, category_diff(0.2, 0.4))
    add("serek homogenizowany waniliowy", (IngredientCategory.NABIAL,), (Color.BIALY,), 70, category_diff(0.3, 0.6))

    # PŁYNY
    add("woda", (IngredientCategory.PLYNY,), (Color.BIALY,), 100, category_diff(0.1, 0.6))
    add("sok jabłkowy", (IngredientCategory.PLYNY,), (Color.ZOLTY,), 100, color_diff())
    add("sok pomarańczowy", (IngredientCategory.PLYNY,), (Color.POMARANCZOWY,), 100, color_diff())
    add("sok marchewkowy", (IngredientCategory.PLYNY,), (Color.POMARANCZOWY,), 80, color_diff(0.3, 0.5))
    add("sok wieloowocowy", (IngredientCategory.PLYNY,), (Color.POMARANCZOWY, Color.CZERWONY), 100, color_diff(0.4, 0.5))

    # ORZECHY
    add("orzechy włoskie", (IngredientCategory.ORZECHY,), (Color.BRAZOWY,), 15, category_diff(0.1, 0.2))
    add("orzechy laskowe", (IngredientCategory.ORZECHY,), (Color.BRAZOWY,), 15, category_diff(0.2, 0.3))
    add("orzeszki ziemne", (IngredientCategory.ORZECHY,), (Color.BRAZOWY,), 15, category_diff(0.1, 0.2))
    add("masło orzechowe", (IngredientCategory.ORZECHY,), (Color.BRAZOWY,), 15, category_diff(0.1, 0.3))

    # NASIONA
    add("słonecznik", (IngredientCategory.NASIONA,), (Color.BIALY, Color.BRAZOWY), 10, category_diff(0.1, 0.3))
    add("pestki dyni", (IngredientCategory.NASIONA,), (Color.ZIELONY,), 10, category_diff(0.1, 0.2))
    add("siemię lniane", (IngredientCategory.NASIONA,), (Color.BRAZOWY,), 10, category_diff(0.1, 0.3))
    add("sezam", (IngredientCategory.NASIONA,), (Color.BIALY, Color.BRAZOWY), 10, category_diff(0.1, 0.3))

    # ZBOŻA
    add("płatki owsiane", (IngredientCategory.ZBOZA,), (Color.BRAZOWY,), 20, category_diff(0.2, 0.4))
    add("musli", (IngredientCategory.ZBOZA,), (Color.BRAZOWY,), 20, category_diff(0.3, 0.4))
    add("granola", (IngredientCategory.ZBOZA,), (Color.BRAZOWY,), 20, category_diff(0.3, 0.4))

    # SŁODZIWA
    add("miód", (IngredientCategory.SLODZIWA,), (Color.ZOLTY, Color.BRAZOWY), 10, color_diff(0.1, 0.3))
    add("cukier", (IngredientCategory.SLODZIWA,), (Color.BIALY,), 10, category_diff(0.1, 0.2))
    add("cukier waniliowy", (IngredientCategory.SLODZIWA,), (Color.BIALY,), 5, category_diff(0.1, 0.3))
    add("syrop klonowy", (IngredientCategory.SLODZIWA,), (Color.BRAZOWY,), 10, color_diff(0.2, 0.3))

    # PRZYPRAWY
    add("cynamon", (IngredientCategory.PRZYPRAWY,), (Color.BRAZOWY,), 2, fixed(0.05))
    add("imbir w proszku", (IngredientCategory.PRZYPRAWY,), (Color.ZOLTY,), 2, fixed(0.1))
    add("kakao", (IngredientCategory.PRZYPRAWY,), (Color.BRAZOWY,), 5, fixed(0.05))
    add("wanilia", (IngredientCategory.PRZYPRAWY,), (Color.BRAZOWY,), 2, fixed(0.05))

    # ZIOŁA
    add("mięta", (IngredientCategory.ZIOLA,), (Color.ZIELONY,), 3, color_diff(0.1, 0.2))
    add("bazylia", (IngredientCategory.ZIOLA,), (Color.ZIELONY,), 3, color_diff(0.1, 0.2))

    # SUSZONE OWOCE
    add("rodzynki", (IngredientCategory.SUSZONE_OWOCE,), (Color.BRAZOWY,), 15, color_diff(0.1, 0.3))
    add("suszone morele", (IngredientCategory.SUSZONE_OWOCE,), (Color.POMARANCZOWY,), 15, color_diff(0.1, 0.3))
    add("suszone śliwki", (IngredientCategory.SUSZONE_OWOCE,), (Color.BRAZOWY,), 15, color_diff(0.1, 0.3))
    add("suszona żurawina", (IngredientCategory.SUSZONE_OWOCE,), (Color.CZERWONY,), 15, color_diff(0.1, 0.3))

    return ingredients

INGREDIENTS = create_ingredients()

DRY_CATEGORIES = {
    IngredientCategory.ORZECHY,
    IngredientCategory.NASIONA,
    IngredientCategory.ZBOZA,
    IngredientCategory.SUSZONE_OWOCE,
}

ACIDIC_FRUITS = {
    "cytryna",
    "kiwi",
    "pomarańcza",
}


def still_required(
    recipe_ingredients: list[Ingredient],
) -> list[Ingredient | IngredientCategory]:

    categories = {
        category
        for ingredient in recipe_ingredients
        for category in ingredient.categories
    }

    required = []

    # Przynajmniej jeden owoc lub warzywo.
    if not categories.intersection({
        IngredientCategory.OWOCE,
        IngredientCategory.WARZYWA,
    }):
        required.extend([
            IngredientCategory.OWOCE,
            IngredientCategory.WARZYWA,
        ])

    # Minimum 80 ml płynów.
    fluid_count = sum(
        1
        for ingredient in recipe_ingredients
        if IngredientCategory.PLYNY in ingredient.categories
    )

    if fluid_count < len(recipe_ingredients) / 3:
        required.append(IngredientCategory.PLYNY)

    return required


def currently_blocked(
    recipe_ingredients: list[Ingredient],
) -> list[Ingredient | IngredientCategory]:

    blocked = []

    names = {
        ingredient.name
        for ingredient in recipe_ingredients
    }

    # 1. Konflikty smakowe.

    if "mleko" in names:
        blocked.extend(
            INGREDIENTS[name]
            for name in ACIDIC_FRUITS
            if name in INGREDIENTS
        )
        blocked.append(INGREDIENTS["woda"])

    if names.intersection(ACIDIC_FRUITS):
        if "mleko" in INGREDIENTS:
            blocked.append(INGREDIENTS["mleko"])

    # 2. Ograniczenie słodzików.

    if IngredientCategory.SLODZIWA in {
        category
        for ingredient in recipe_ingredients
        for category in ingredient.categories
    }:
        blocked.append(IngredientCategory.SLODZIWA)

    # 3. Ograniczenie przypraw.

    spice_count = sum(
        IngredientCategory.PRZYPRAWY in ingredient.categories
        for ingredient in recipe_ingredients
    )

    if float(spice_count) >= len(recipe_ingredients) / 3:
        blocked.append(IngredientCategory.PRZYPRAWY)

    # 4. Ograniczenie ilości suchych składników.

    dry_count = sum(
        1
        for ingredient in recipe_ingredients
        if DRY_CATEGORIES.intersection(ingredient.categories)
    )

    if float(dry_count) >= len(recipe_ingredients) / 2:
        blocked.extend(DRY_CATEGORIES)

    # 5. Usuń składniki już obecne w recepturze.
    blocked = [
        item for item in blocked
        if isinstance(item, Ingredient) and item.name not in names
        or isinstance(item, IngredientCategory)
    ]
    result: list[Ingredient | IngredientCategory] = []
    seen = set()

    # 6. Usuń wodę gdy jest już sok
    if any(name.startswith("sok") for name in names):
        if "woda" in INGREDIENTS:
            blocked.append(INGREDIENTS["woda"])
    
    for item in blocked:
        key = (
            ("ingredient", item.name)
            if isinstance(item, Ingredient)
            else ("category", item)
        )

        if key not in seen:
            seen.add(key)
            result.append(item)


    return result

input_difficulty = 5.0

def get_ingredients_count():
    base = input_difficulty * 4 / 9  + 25/9
    random_factor = random.uniform(-1, 1) * base / 2.7
    result = max(min(base + random_factor, 10.0), 3.0)
    # print(f"Base: {base}, Random Factor: {random_factor}, Result: {result}")
    return round(result)

ingredience_count = get_ingredients_count()
print(ingredience_count)

import copy
def get_valid_candidates(recipe: list[Ingredient], required: list[Ingredient | IngredientCategory], blocked: list[Ingredient | IngredientCategory]) -> list[Ingredient]: 
    candidates = copy.deepcopy(list(INGREDIENTS.values()))
    for ingredient in recipe:
        candidates.remove(ingredient)
    for blocked_item in blocked:
        if isinstance(blocked_item, Ingredient):
            if blocked_item in candidates:
                candidates.remove(blocked_item)
        elif isinstance(blocked_item, IngredientCategory):
            candidates = [
                item for item in candidates
                if blocked_item not in item.categories
            ]
    random.shuffle(required)
    for required_item in required:
        if isinstance(required_item, Ingredient):
            if required_item not in candidates:
                continue
            else:
                candidates = [required_item]
                break
        elif isinstance(required_item, IngredientCategory):
            category_candidates = [
                item for item in candidates
                if required_item in item.categories
            ]
            if category_candidates:
                candidates = [random.choice(category_candidates)]
                break
    return candidates

recipe = []

while len(recipe) < ingredience_count:
    required = still_required(recipe)
    blocked = currently_blocked(recipe)

    candidates = get_valid_candidates(
        recipe,
        required,
        blocked,
    )

    if not candidates:
        break

    recipe.append(random.choice(candidates))

print(recipe)