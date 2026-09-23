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
        import pymupdf
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required. Run: python -m pip install PyMuPDF") from exc

    request = Request(source_url, headers={"User-Agent": "TEIN/1.0 event-media-extractor"})
    with urlopen(request, timeout=20) as response:
        pdf_bytes = response.read()

    document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        if page_number > len(document):
            raise ValueError("The cited publication page does not exist.")

        page = document[page_number - 1]
        page_area = abs(page.rect.width * page.rect.height)
        candidates = []

        # Use the page's actual image placement, not just the largest embedded
        # image. This prevents full-page backgrounds/logos from winning.
        for block in page.get_text("dict").get("blocks", []):
            if block.get("type") != 1:
                continue

            bbox = block.get("bbox")
            if not bbox:
                continue

            width = float(block.get("width", 0))
            height = float(block.get("height", 0))
            area = width * height
            if width < 240 or height < 180 or area <= 0:
                continue

            placement_area = max(0.0, (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]))
            coverage = placement_area / page_area if page_area else 1.0

            # Ignore full-page backgrounds and decorative panels.
            if coverage > 0.72:
                continue

            image_bytes = block.get("image")
            if not image_bytes:
                continue

            candidates.append({
                "score": area * (1.0 - coverage * 0.35),
                "width": width,
                "height": height,
                "image": image_bytes,
                "ext": (block.get("ext") or "").lower(),
            })

        # Fallback for PDFs whose image placement is not exposed as blocks.
        if not candidates:
            for image in page.get_images(full=True):
                xref = image[0]
                try:
                    info = document.extract_image(xref)
                    width = int(info.get("width", 0))
                    height = int(info.get("height", 0))
                    if width >= 240 and height >= 180:
                        candidates.append({
                            "score": width * height,
                            "width": width,
                            "height": height,
                            "image": info["image"],
                            "ext": (info.get("ext") or "").lower(),
                        })
                except Exception:
                    continue

        if not candidates:
            raise ValueError("No embedded event photograph was found on the cited page.")

        best = max(candidates, key=lambda item: item["score"])
        image_bytes = best["image"]
        image_ext = best["ext"]

        if image_ext in {"jpg", "jpeg"}:
            with open(output_path, "wb") as output:
                output.write(image_bytes)
        else:
            pixmap = pymupdf.Pixmap(image_bytes)
            if pixmap.alpha or (pixmap.colorspace and pixmap.colorspace.n > 3):
                pixmap = pymupdf.Pixmap(pymupdf.csRGB, pixmap)
            pixmap.save(output_path, output="jpeg", jpg_quality=88)
            pixmap = None

    finally:
        document.close()

    return output_path
