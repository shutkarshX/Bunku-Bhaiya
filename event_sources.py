"""TEIN event-source registry.

This is the discovery map, not the event database. A source tells TEIN where
to look; an event becomes publishable only after it has been normalized and
verified.
"""

EVENT_SOURCES = (
    {
        "id": "niet-happenings",
        "name": "NIET Happenings",
        "source_type": "official",
        "url": "https://www.niet.co.in/happenings",
        "scope": "campus",
        "enabled": True,
    },
    {
        "id": "niet-events",
        "name": "NIET Events",
        "source_type": "official",
        "url": "https://www.niet.co.in/happenings/events",
        "scope": "campus",
        "enabled": True,
    },
    {
        "id": "niet-clubs",
        "name": "NIET Student Clubs & Societies",
        "source_type": "official",
        "url": "https://www.niet.co.in/students-life/student-clubs-societies",
        "scope": "clubs",
        "enabled": True,
    },
)


def get_event_sources():
    """Return enabled discovery sources."""
    return [source for source in EVENT_SOURCES if source.get("enabled")]
