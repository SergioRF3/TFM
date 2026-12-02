"""
Categorías de prendas del benchmark DeepFashion (Category and Attribute Prediction).

Fuente: Anno_coarse/list_category_cloth.txt. El índice de la lista coincide con la
salida del modelo (category_label - 1, tal y como se entrena en el notebook).

Tipo de categoría:
    1 = parte superior, 2 = parte inferior, 3 = cuerpo entero
"""

CATEGORY_TYPE_NAMES = {1: "superior", 2: "inferior", 3: "cuerpo_entero"}

_CATEGORIES = [
    ("Anorak", 1), ("Blazer", 1), ("Blouse", 1), ("Bomber", 1), ("Button-Down", 1),
    ("Cardigan", 1), ("Flannel", 1), ("Halter", 1), ("Henley", 1), ("Hoodie", 1),
    ("Jacket", 1), ("Jersey", 1), ("Parka", 1), ("Peacoat", 1), ("Poncho", 1),
    ("Sweater", 1), ("Tank", 1), ("Tee", 1), ("Top", 1), ("Turtleneck", 1),
    ("Capris", 2), ("Chinos", 2), ("Culottes", 2), ("Cutoffs", 2), ("Gauchos", 2),
    ("Jeans", 2), ("Jeggings", 2), ("Jodhpurs", 2), ("Joggers", 2), ("Leggings", 2),
    ("Sarong", 2), ("Shorts", 2), ("Skirt", 2), ("Sweatpants", 2), ("Sweatshorts", 2),
    ("Trunks", 2),
    ("Caftan", 3), ("Cape", 3), ("Coat", 3), ("Coverup", 3), ("Dress", 3),
    ("Jumpsuit", 3), ("Kaftan", 3), ("Kimono", 3), ("Nightdress", 3), ("Onesie", 3),
    ("Robe", 3), ("Romper", 3), ("Shirtdress", 3), ("Sundress", 3),
]

NUM_CATEGORIES = len(_CATEGORIES)  # 50


def category_info(category_id: int) -> dict:
    """Nombre y tipo (superior/inferior/cuerpo_entero) de un índice de salida del modelo."""
    name, type_id = _CATEGORIES[category_id]
    return {
        "category_id": category_id,
        "category_name": name,
        "category_type": CATEGORY_TYPE_NAMES[type_id],
    }
