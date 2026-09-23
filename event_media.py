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


def _photo_score(document, xref, info):
    """Prefer photographic images over white/black decorative raster assets."""
    try:
        import fitz

        width = int(info.get("width", 0))
        height = int(info.get("height", 0))
        if width < 240 or height < 180:
            return None

        pix = fitz.Pixmap(document, xref)
        if pix.alpha:
            pix = fitz.Pixmap(fitz.csRGB, pix)

        samples = pix.samples
        channels = pix.n
        if channels < 3 or not samples:
            return None

        # Sample pixels rather than scanning every pixel.
        step = max(channels, len(samples) // 4000)
        values = []
        colourful = 0
        non_blank = 0

        for i in range(0, len(samples) - channels + 1, step):
            r, g, b = samples[i], samples[i + 1], samples[i + 2]
            values.append((r, g, b))
            if max(r, g, b) - min(r, g, b) >= 18:
                colourful += 1
            if min(r, g, b) < 242:
                non_blank += 1

        if not values:
            return None

        colourful_ratio = colourful / len(values)
        non_blank_ratio = non_blank / len(values)

        # Decorative white/black borders tend to have very low colourfulness.
        # Real event photographs generally contain substantially more varied pixels.
        if non_blank_ratio < 0.04:
            return None

        area = width * height
        return area * (0.35 + colourful_ratio * 2.5) * (0.35 + non_blank_ratio)


    except Exception:
        return None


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
    digest = hashlib.sha256(f"v2-photo|{cache_key}".encode("utf-8")).hexdigest()[:20]
    output_path = os.path.join(CACHE_DIR, f"{digest}.jpg")
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        return output_path

    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError(
            "PyMuPDF is required for event photo extraction. Run: pip install PyMuPDF"
        ) from exc

    request = Request(
        source_url,
        headers={"User-Agent": "TEIN/1.0 event-media-extractor"},
    )
    with urlopen(request, timeout=20) as response:
        pdf_bytes = response.read()

    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_number > len(document):
            raise ValueError("The cited publication page does not exist.")

        page = document[page_number - 1]
        candidates = []
        page_area = abs(page.rect.width * page.rect.height)

        # PDF newsletters commonly place a full-page parchment/texture/background
        # image behind the actual photographs. Use placement geometry so the
        # background cannot win merely because its raw pixel dimensions are huge.
        image_infos = page.get_image_info(xrefs=True)

        for image_info in image_infos:
            xref = image_info.get("xref")
            bbox = image_info.get("bbox")
            if not xref or not bbox:
                continue

            bbox_area = abs(bbox[2] - bbox[0]) * abs(bbox[3] - bbox[1])
            placement_ratio = bbox_area / page_area if page_area else 1

            # Treat images covering most of the page as layout/background assets.
            if placement_ratio >= 0.78:
                continue

            try:
                info = document.extract_image(xref)
                score = _photo_score(document, xref, info)
                if score is None:
                    continue

                # Prefer substantial photo regions, while strongly penalizing
                # tiny decorative icons/logos.
                placement_score = max(0.15, min(1.0, placement_ratio * 2.2))
                score *= placement_score
                candidates.append((score, bbox_area, xref, info))
            except Exception:
                continue

        if not candidates:
            raise ValueError("No photographic image was found on the cited page.")

        _, _, xref, info = max(candidates, key=lambda item: item[0])

        # Preserve JPEG bytes when possible; otherwise convert the selected image.
        image_bytes = info["image"]
        image_ext = info.get("ext", "").lower()

        if image_ext in {"jpg", "jpeg"}:
            with open(output_path, "wb") as output:
                output.write(image_bytes)
        else:
            pixmap = fitz.Pixmap(document, xref)
            if pixmap.alpha or (pixmap.colorspace and pixmap.colorspace.n > 3):
                pixmap = fitz.Pixmap(fitz.csRGB, pixmap)
            pixmap.save(output_path, output="jpeg", jpg_quality=90)

    finally:
        document.close()

    return output_path
