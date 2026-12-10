"""Draws names onto the template - the Python version of generateSingleCertificate(),
buildMixedFontText() and validateFontSupportsNames()."""

import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageColor, ImageDraw, ImageFont

from validation import FONT_FILES, InvalidInputError

FONTS_DIR = Path(__file__).parent / "fonts"   # the fonts/ folder next to this file

ITALIC_SLANT = 0.2   # how far italic text leans: 0.2 = 1 px right for every 5 px up

# Fonts that are not in the dropdown but fill gaps in a chosen font.
# Noto Sans Devanagari has no English letters or digits, so the English parts of
# names like "Ritesh (रितेश)" are drawn with its matching Latin font, Noto Sans.
FALLBACK_FILES = {"Noto Sans": "NotoSans-Regular.ttf"}
FALLBACK_FOR = {"Noto Sans Devanagari": "Noto Sans"}


@dataclass
class TextStyle:
    """How the name should look. Like a small Java class with only fields (or a Java record)."""
    font: str
    size: int
    color: str          # "#RRGGBB"
    bold: bool = False
    italic: bool = False


# ---------- Fonts ----------

def font_path(font_name: str) -> Path:
    return FONTS_DIR / (FONT_FILES.get(font_name) or FALLBACK_FILES[font_name])


@lru_cache(maxsize=64)
def load_font(font_name: str, size: int) -> ImageFont.FreeTypeFont:
    """Loads a .ttf file at a given size. @lru_cache remembers results, so each
    (font, size) pair is read from disk only once - like the fontCache map in Java."""
    return ImageFont.truetype(str(font_path(font_name)), size)


@lru_cache(maxsize=32)
def characters_in(font_name: str) -> frozenset[int]:
    """Every character the font file can draw (read from its 'cmap' table with fontTools).
    This is what Java's font.canDisplay() checked."""
    return frozenset(TTFont(str(font_path(font_name))).getBestCmap())


def font_for(char: str, font_name: str) -> str | None:
    """Which font should draw this character: the chosen one, its fallback, or None (neither can)."""
    if ord(char) in characters_in(font_name):
        return font_name
    fallback = FALLBACK_FOR.get(font_name)
    if fallback and ord(char) in characters_in(fallback):
        return fallback
    return None


def split_into_runs(text: str, font_name: str) -> list[tuple[str, str]]:
    """'Ritesh (रितेश)' with Noto Sans Devanagari ->
    [('Ritesh', 'Noto Sans'), (' (रितेश)', 'Noto Sans Devanagari')].
    Spaces and brackets stay with whatever came before, so words aren't split up."""
    runs: list[tuple[str, str]] = []
    for char in text:
        name = font_for(char, font_name) or font_name
        if runs and (runs[-1][1] == name or char.isspace()):
            runs[-1] = (runs[-1][0] + char, runs[-1][1])      # same font: extend the current run
        else:
            runs.append((char, name))                          # font changes: start a new run
    return runs


def check_font_supports_names(font_name: str, names: list[str]) -> None:
    """Stops BEFORE drawing if some names have characters the font can't draw.
    Otherwise Pillow silently draws empty boxes and the user downloads useless certificates."""
    unsupported = [n for n in names if any(font_for(c, font_name) is None for c in n)]
    if not unsupported:
        return

    examples = ", ".join(unsupported[:5])
    if len(unsupported) > 5:
        examples += f" and {len(unsupported) - 5} more"
    message = f"The font '{font_name}' cannot display these names: {examples}."
    # unicodedata.name('र') -> 'DEVANAGARI LETTER RA'
    if any("DEVANAGARI" in unicodedata.name(c, "") for n in unsupported for c in n):
        message += " For Marathi or Hindi names, choose 'Noto Sans Devanagari'."
    raise InvalidInputError(message)


# ---------- Drawing ----------

def open_template(data: bytes) -> Image.Image:
    """Opens the uploaded template once, as plain RGB (no transparency), ready to copy."""
    with Image.open(BytesIO(data)) as image:
        return image.convert("RGB")


def write_text(draw: ImageDraw.ImageDraw, text: str, x: int, y: int, style: TextStyle) -> None:
    """Writes the text so that its middle sits on (x, y), switching fonts where needed."""
    color = ImageColor.getrgb(style.color)        # "#1F3FD1" -> (31, 63, 209)
    # Our font files only have a "Regular" style, so bold is faked by drawing an
    # outline in the same colour around each letter (Java faked it too).
    outline = max(1, style.size // 30) if style.bold else 0
    runs = split_into_runs(text, style.font)

    if len(runs) == 1:
        # One font: anchor="mm" puts the MIDDLE of the text (left-right and top-bottom) on (x, y).
        # This replaces the textWidth / ascent / descent maths in the Java version.
        font = load_font(runs[0][1], style.size)
        draw.text((x, y), text, font=font, fill=color, anchor="mm",
                  stroke_width=outline, stroke_fill=color)
        return

    # Several fonts ("Ritesh (रितेश)"): measure every piece, then draw them side by side.
    fonts = [load_font(name, style.size) for _, name in runs]
    widths = [font.getlength(part) for (part, _), font in zip(runs, fonts)]
    ascent = max(font.getmetrics()[0] for font in fonts)    # tallest part above the baseline
    descent = max(font.getmetrics()[1] for font in fonts)   # deepest part below it

    cursor_x = x - sum(widths) / 2                 # start so that the whole line is centred
    baseline_y = y + (ascent - descent) / 2        # same vertical centring as Java
    for (part, _), font, width in zip(runs, fonts, widths):
        # anchor="ls" = (left edge, baseline), so all pieces share one baseline
        draw.text((cursor_x, baseline_y), part, font=font, fill=color, anchor="ls",
                  stroke_width=outline, stroke_fill=color)
        cursor_x += width


def draw_name(template: Image.Image, name: str, x: int, y: int, style: TextStyle) -> Image.Image:
    """Returns a NEW image: the template with the name centred on (x, y)."""
    certificate = template.copy()                 # never draw on the original template

    if not style.italic:
        write_text(ImageDraw.Draw(certificate), name, x, y, style)
        return certificate

    # Italic: draw the text on a transparent layer, slant that layer, then lay it on top.
    layer = Image.new("RGBA", certificate.size, (0, 0, 0, 0))
    write_text(ImageDraw.Draw(layer), name, x, y, style)
    # Shear: each row of pixels moves right in proportion to how far above y it is.
    # (x, y) itself doesn't move, so the name stays centred on your click.
    slanted = layer.transform(layer.size, Image.Transform.AFFINE,
                              (1, ITALIC_SLANT, -ITALIC_SLANT * y, 0, 1, 0),
                              resample=Image.Resampling.BICUBIC)
    certificate.paste(slanted, (0, 0), slanted)   # the 3rd argument = use the layer's transparency
    return certificate


def to_png_bytes(image: Image.Image) -> bytes:
    """Saves the image as PNG into memory (no temp files) and returns the bytes.
    compress_level=3 is a bit bigger than the default (6) but much faster - it matters for 500 files."""
    buffer = BytesIO()
    image.save(buffer, format="PNG", compress_level=3)
    return buffer.getvalue()
