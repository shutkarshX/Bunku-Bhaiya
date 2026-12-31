from core.schemas.errors import ParseError
from core.scrape.client import PortalClient

HOME_PAGE_PATH = "/home.htm"
CHECK_PROFILE_IMAGE_PATH = "/stu_checkProfileImage.json"
PROFILE_IMAGE_PATH = "/getStudentProfileImage.json"


def fetch_profile_photo(client: PortalClient) -> bytes | None:
    """Fetch raw profile photo bytes for the logged-in student, or None if unset.

    # UNKNOWN: Whether /home.htm must be visited on a fresh session before calling
    # these endpoints, and what /getStudentProfileImage.json returns when isImage is False,
    # have not been tested live.
    """
    client.visit(HOME_PAGE_PATH)

    status_payload = client.get_json(CHECK_PROFILE_IMAGE_PATH)
    if not isinstance(status_payload, dict) or not isinstance(
        status_payload.get("isImage"), bool
    ):
        raise ParseError(
            "Unexpected payload from profile image check endpoint (expected dict with bool 'isImage')"
        )

    if not status_payload["isImage"]:
        return None

    return client.get_bytes(PROFILE_IMAGE_PATH)
