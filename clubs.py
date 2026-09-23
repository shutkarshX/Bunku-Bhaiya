    # Club-specific local assets live in profile.json so deployment does not depend on external image hosts.
    handbook = HANDBOOK_CLUB_DETAILS.get(club.get("slug", ""), {})
    handbook_context = list(HANDBOOK_CLUB_CONTEXT.get("all", []))
    handbook_context.extend(HANDBOOK_CLUB_CONTEXT.get(handbook.get("department_note", ""), []))
    merged = {**handbook, **overrides, "handbook_context": handbook_context}
    # Preserve handbook facts/sources that were already curated per club, while
    # allowing the individual profile file to remain the higher-priority layer.
    if handbook.get("handbook_facts") and overrides.get("handbook_facts"):
        merged["handbook_facts"] = overrides["handbook_facts"]
    if handbook.get("sources") and overrides.get("sources"):
        merged["sources"] = overrides["sources"]
    if handbook.get("activities") and overrides.get("activities"):
        merged["activities"] = overrides["activities"]
    club = {**club, **merged}

    sources = list(club.get("sources", [])) or [
        {
            "type": "official",
            "label": "NIET student-club information",
            "url": CLUB_SOURCE_URL,
            "supports": ["identity", "category", "description"],
        }
    ]

    return {
        **club,
        # These are curated current values. Historical/alternate names stay
        # here instead of silently replacing the stable slug.
        "aliases": list(club.get("aliases", [])),
        "links": dict(club.get("links", {})),
        "activities": list(club.get("activities", [])),
        "events": list(club.get("events", [])),
        "images": list(club.get("images", [])),
        "achievements": list(club.get("achievements", [])),
        "historical_leadership": list(club.get("historical_leadership", [])),
        "historical_notes": list(club.get("historical_notes", [])),
        "recruitment": club.get("recruitment"),
        # Sources describe where information came from; they do not
        # automatically become the current truth. Curation decides that.
        "sources": sources,
        "curation": {
            "status": club.get("curation_status", "baseline"),
            "last_reviewed": club.get("last_reviewed"),
        },
        # Keep this field for existing templates/consumers while sources grow.
        "source_url": club.get("source_url", CLUB_SOURCE_URL),
        "assets": dict(club.get("assets", {})),
    }


def _discovered_clubs():
    """Return profile-backed clubs discovered outside the static baseline."""
    known = {club.get("slug") for club in CLUBS}
    discovered = []
    if not CLUB_DATA_DIR.exists():
        return discovered
    for profile_path in sorted(CLUB_DATA_DIR.glob("*/profile.json")):
        slug = profile_path.parent.name
        if slug in known:
            continue
        data = _load_club_overrides(slug)
        if not data.get("name"):
            continue
        discovered.append({
            "slug": slug,
            "name": data["name"],
            "category": data.get("category", data.get("scope", "Student Club").replace("_", " ").title()),
            "mark": data.get("mark", (data["name"][:1] or "C").upper()),
            "description": data.get("description", data.get("handbook_summary", "Officially documented NIET student community.")),
        })
    return discovered


def get_clubs():
    """Return the baseline directory plus profile-backed official discoveries."""
    return [_with_source(club) for club in [*CLUBS, *_discovered_clubs()]]


def get_club(slug):
    """Return a published club by slug, or None when it does not exist."""
    normalized = str(slug or "").strip().lower()
    club = next(
        (club for club in [*CLUBS, *_discovered_clubs()] if club.get("slug") == normalized),
        None,
    )
    return _with_source(club) if club else None