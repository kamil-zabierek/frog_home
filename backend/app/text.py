"""Pomocnicze funkcje tekstowe."""

import re
import unicodedata

# Polskie litery, których NFKD nie rozkłada na literę + znak diakrytyczny.
_PL = str.maketrans({"ł": "l", "Ł": "L"})


def normalize_key(text: str) -> str:
    """Klucz do porównań bez względu na wielkość liter.

    Liczony w Pythonie i trzymany w osobnej kolumnie z unikalnym indeksem:
    lower() w SQLite nie obsługuje polskich znaków (Ł, Ż…).
    """
    return text.strip().lower()


def slugify(text: str, max_length: int = 30, fallback: str = "kategoria") -> str:
    plain = unicodedata.normalize("NFKD", text.translate(_PL)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.lower()).strip("_")[:max_length] or fallback
