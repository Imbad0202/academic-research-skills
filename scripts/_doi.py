"""Identifier comparison and failure type shared by the DOI authority gate."""
from string import ascii_lowercase, ascii_uppercase

_ASCII_LOWER = str.maketrans(ascii_uppercase, ascii_lowercase)


def fold_doi(doi: str) -> str:
    """Fold ASCII letters while preserving every non-ASCII character."""
    return doi.translate(_ASCII_LOWER)


class DoiAuthorityUnavailable(Exception):
    """Transport failure or an unusable authority response."""
