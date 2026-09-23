"""Lazy extraction of real event photographs embedded in official NIET PDFs."""

import hashlib
import os
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ALLOWED_HOSTS = {"niet.co.in", "www.niet.co.in"}
CACHE_DIR = os.path.join(os.path.dirname(__file__), "static", "assets", "events")


def _safe_source(url):
    parsed = urlparse(str(url or "").strip())
    return (
        parsed.scheme == "https"
        and parsed.netloc.lower() in ALLOWED_HOSTS
        and parsed.path.lower().endswith(".pdf")
    )


def extract_event_image(source_url, page_number, cache_key):
    if not _safe_source(source_url):
        raise ValueError("Event media source must be an official NIET PDF.")

    try:
        page_number = int(page_number)
    except (TypeError, ValueError):
        raise ValueError("A valid publication page is required.")
    if page_number < 1:
        raise ValueError("Publication page must be 1 or greater.")

    os.makedirs(CACHE_DIR, exist_ok=True)
    digest = hashlib.sha256(str(cache_key).encode("utf-8")).hexdigest()[:20]
    output_path = os.path.join(CACHE_DIR, f"{digest}.jpg")
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        return output_path

    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required for event photo extraction. Run: pip install PyMuPDF") from exc

    request = Request(source_url, headers={"User-Agent": "TEIN/1.0 event-media-extractor"})
    with urlopen(request, timeout=20) as response:
        pdf_bytes = response.read()

    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_number > len(document):
            raise ValueError("The cited publication page does not exist.")

        page = document[page_number - 1]
        candidates = []

        for image in page.get_images(full=True):
            xref = image[0]
            try:
                info = document.extract_image(xref)
                width = int(info.get("width", 0))
                height = int(info.get("height", 0))
                if width >= 240 and height >= 180:
                    candidates.append((width * height, xref, info))
            except Exception:
                continue

        if not candidates:
            raise ValueError("No embedded event photograph was found on the cited page.")

        _, xref, info = max(candidates, key=lambda item: item[0])
        image_bytes = info["image"]
        image_ext = info.get("ext", "").lower()

        if image_ext in {"jpg", "jpeg"}:
            with open(output_path, "wb") as output:
                output.write(image_bytes)
        else:
            pixmap = fitz.Pixmap(image_bytes)
            if pixmap.alpha or pixmap.colorspace and pixmap.colorspace.n > 3:
                pixmap = fitz.Pixmap(fitz.csRGB, pixmap)
            pixmap.save(output_path, output="jpeg", jpg_quality=88)

    finally:
        document.close()

    return output_path
