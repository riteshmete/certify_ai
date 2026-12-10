"""Draws every certificate and packs them into one ZIP - the Python version of
generateCertificates(), buildUniqueFileName() and createZipFile()."""

import logging
import unicodedata
import zipfile
from io import BytesIO

from renderer import TextStyle, draw_name, open_template, to_png_bytes

logger = logging.getLogger("certify")   # like the SLF4J logger in Java


def safe_file_name(name: str) -> str:
    """'Mete, Ritesh' -> 'Mete_Ritesh'. Keeps letters, accents and digits from any
    language (Marathi too) and drops characters that are unsafe in file names."""
    cleaned = []
    for char in "_".join(name.split()):                 # spaces -> one underscore
        category = unicodedata.category(char)           # 'Lu' = letter, 'Mn' = mark, 'Nd' = digit...
        if category[0] in "LMN" or char in "._-":       # Letter, Mark (matras), Number
            cleaned.append(char)
    return "".join(cleaned).strip("._") or "Recipient"


def unique_file_name(name: str, used: set[str]) -> str:
    """'John Doe' -> John_Doe_Certificate.png, the next 'John Doe' -> John_Doe_2_Certificate.png.
    Without this, two rows with the same name would overwrite each other in the ZIP."""
    base = safe_file_name(name)
    candidate, counter = base, 2
    # Compare in lower case: Windows treats John_Doe and john_doe as the same file
    while candidate.lower() in used:
        candidate = f"{base}_{counter}"
        counter += 1
    used.add(candidate.lower())
    return f"{candidate}_Certificate.png"


def build_zip(template_bytes: bytes, names: list[str], x: int, y: int, style: TextStyle) -> bytes:
    """Draws one certificate per name and returns a ZIP file's bytes - all in memory, no temp folder."""
    template = open_template(template_bytes)           # decode the template once, not 500 times
    used_names: set[str] = set()
    created = 0

    buffer = BytesIO()
    # ZIP_STORED = no compression: PNGs are already compressed, squeezing them again only wastes time
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name in names:
            try:
                certificate = draw_name(template, name, x, y, style)
                archive.writestr(unique_file_name(name, used_names), to_png_bytes(certificate))
                created += 1
            except Exception:
                # One bad name shouldn't stop the other 499 (same as the Java version)
                logger.exception("Failed to generate certificate for %r", name)

    if created == 0:
        raise RuntimeError("No certificates were generated.")

    logger.info("Generated %d certificates.", created)
    return buffer.getvalue()
