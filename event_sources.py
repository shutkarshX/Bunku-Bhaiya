"""TEIN event-source registry.

These are real-world collection channels, not claimed automatic integrations.
Private WhatsApp/Telegram conversations and word-of-mouth are represented as
submission channels; TEIN does not pretend it can read them automatically.
"""

EVENT_SOURCES = (
    {"id": "instagram", "name": "Instagram", "source_type": "instagram", "scope": "public", "enabled": True},
    {"id": "whatsapp", "name": "WhatsApp", "source_type": "whatsapp", "scope": "private", "enabled": True},
    {"id": "telegram", "name": "Telegram", "source_type": "telegram", "scope": "private_or_public", "enabled": True},
    {"id": "poster", "name": "Posters / PDFs", "source_type": "poster", "scope": "campus", "enabled": True},
    {"id": "word-of-mouth", "name": "Word of mouth", "source_type": "word_of_mouth", "scope": "student", "enabled": True},
    {"id": "club-submission", "name": "Club submission", "source_type": "club_submission", "scope": "club", "enabled": True},
    {"id": "student-submission", "name": "Student submission", "source_type": "student_submission", "scope": "student", "enabled": True},
    {"id": "department-submission", "name": "Department submission", "source_type": "department_submission", "scope": "department", "enabled": True},
)


def get_event_sources():
    """Return enabled event collection channels."""
    return [source for source in EVENT_SOURCES if source.get("enabled")]
