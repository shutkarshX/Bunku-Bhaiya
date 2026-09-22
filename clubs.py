"""Club directory data and lookup helpers for TEIN.

The directory starts empty so TEIN never publishes invented institutional
information. A curated or database-backed source can populate CLUBS later.
"""

CLUBS = ()


def get_clubs():
    """Return the currently published club directory."""
    return list(CLUBS)


def get_club(slug):
    """Return a published club by slug, or None when it does not exist."""
    normalized = str(slug or "").strip().lower()
    return next(
        (club for club in CLUBS if club.get("slug") == normalized),
        None,
    )
