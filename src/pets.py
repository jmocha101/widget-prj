from pathlib import Path


DEFAULT_PET_TYPE = 'squirrel'
PET_OPTIONS = (
    ('squirrel', '다람쥐', 'squirrel.png'),
    ('owl', '부엉이', 'owl.png'),
    ('cat', '고양이', 'cat.png'),
)
_PET_MAP = {key: (label, filename) for key, label, filename in PET_OPTIONS}


def normalize_pet_type(value: str | None) -> str:
    return value if value in _PET_MAP else DEFAULT_PET_TYPE


def pet_display_name(pet_type: str | None) -> str:
    return _PET_MAP[normalize_pet_type(pet_type)][0]


def pet_image_path(pet_type: str | None) -> Path:
    filename = _PET_MAP[normalize_pet_type(pet_type)][1]
    return Path(__file__).resolve().parent.parent / 'assets' / 'pets' / filename
