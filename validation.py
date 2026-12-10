"""Input checks for /save - the Python version of FileValidator.java + validateInputs()."""

import re
from io import BytesIO

from PIL import Image, UnidentifiedImageError

# ---------- Limits (same as the Java version) ----------
MAX_TEMPLATE_BYTES = 10 * 1024 * 1024   # 10 MB
MAX_CSV_BYTES = 5 * 1024 * 1024         # 5 MB
MIN_FONT_SIZE = 1
MAX_FONT_SIZE = 200

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "bmp", "webp"}
# "application/octet-stream" means "unknown type": some tools send it for .webp.
# That's fine - the Pillow check below looks at the real file content anyway.
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/bmp", "image/webp",
                       "application/octet-stream"}
# What Pillow reports after reading the file's first bytes (the real format, whatever the name says)
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "GIF", "BMP", "WEBP"}

# Windows sends "application/vnd.ms-excel" for .csv files when Excel is installed
ALLOWED_CSV_TYPES = {"text/csv", "application/csv", "text/plain",
                     "application/vnd.ms-excel", "application/octet-stream"}

# Font name shown in the dropdown -> font file in fonts/ (used again in Step 6)
FONT_FILES = {
    "Times New Roman": "TimesNewRoman-Regular.ttf",
    "Arial": "Arial-Regular.ttf",
    "Georgia": "Georgia-Regular.ttf",
    "Great Vibes": "GreatVibes-Regular.ttf",
    "Alex Brush": "AlexBrush-Regular.ttf",
    "Allura": "Allura-Regular.ttf",
    "Dancing Script": "DancingScript-Regular.ttf",
    "Playfair Display": "PlayfairDisplay-Regular.ttf",
    "Cinzel": "Cinzel-Regular.ttf",
    "Montserrat": "Montserrat-Regular.ttf",
    "Courier New": "CourierNew-Regular.ttf",
    "Verdana": "Verdana-Regular.ttf",
    "Trebuchet MS": "TrebuchetMS-Regular.ttf",
    "Impact": "Impact-Regular.ttf",
    "Noto Sans Devanagari": "NotoSansDevanagari-Regular.ttf",
}

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")   # e.g. #1F3FD1


class InvalidInputError(Exception):
    """Raised when the user sent something we can't use. The message is shown to the user."""


def get_extension(filename: str | None) -> str | None:
    """'Photo.PNG' -> 'png'. Returns None if there is no extension."""
    if not filename or "." not in filename:
        return None
    extension = filename.rsplit(".", 1)[1].lower()
    return extension or None


def validate_template(filename: str | None, content_type: str | None, data: bytes) -> tuple[int, int]:
    """Checks the template image and returns its (width, height) in pixels."""
    if not data:
        raise InvalidInputError("Template image is required.")

    # Check the size first, before spending time decoding a huge file
    if len(data) > MAX_TEMPLATE_BYTES:
        raise InvalidInputError("Template image is too large. Maximum size is 10 MB.")

    if get_extension(filename) not in ALLOWED_IMAGE_EXTENSIONS:
        raise InvalidInputError("Invalid template image. Please upload a JPG, PNG, GIF, BMP, or WEBP image.")

    if content_type and content_type.lower() not in ALLOWED_IMAGE_TYPES:
        raise InvalidInputError("Invalid template image. Please upload a JPG, PNG, GIF, BMP, or WEBP image.")

    # The real test: can Pillow open it, and is it really one of our formats?
    # Pillow looks at the file's first bytes (its "magic bytes"), not at its name.
    try:
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            width, height = image.size
            image.verify()   # checks the file isn't broken
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise InvalidInputError("The template file is not a readable image.")

    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise InvalidInputError("Invalid template image. Please upload a JPG, PNG, GIF, BMP, or WEBP image.")

    return width, height


def validate_csv(filename: str | None, content_type: str | None, data: bytes) -> None:
    if not data:
        raise InvalidInputError("CSV file is empty. Please upload a CSV containing names.")

    if len(data) > MAX_CSV_BYTES:
        raise InvalidInputError("CSV file is too large. Maximum size is 5 MB.")

    if get_extension(filename) != "csv":
        raise InvalidInputError("Invalid CSV file. Please upload a valid .csv file.")

    if content_type and content_type.lower() not in ALLOWED_CSV_TYPES:
        raise InvalidInputError("Invalid CSV file. Please upload a valid .csv file.")


def validate_settings(font: str, font_size: int, name_x: int, name_y: int,
                      font_color: str, image_width: int, image_height: int) -> None:
    if font.strip() not in FONT_FILES:
        raise InvalidInputError(f"Unsupported font: {font}")

    if not MIN_FONT_SIZE <= font_size <= MAX_FONT_SIZE:
        raise InvalidInputError(f"Font size must be between {MIN_FONT_SIZE} and {MAX_FONT_SIZE}.")

    if not HEX_COLOR.match(font_color):
        raise InvalidInputError("Text colour must look like #1F3FD1.")

    # New compared to Java: the point must be ON the image, not just positive
    if not (0 <= name_x < image_width and 0 <= name_y < image_height):
        raise InvalidInputError(
            f"Name position ({name_x}, {name_y}) is outside the template "
            f"({image_width} × {image_height} px). Click on the template again."
        )
