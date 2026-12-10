"""Reads recipient names from the uploaded CSV - the Python version of readCSVFile() + decodeCsv()."""

import csv
import io

from validation import InvalidInputError

MAX_RECIPIENTS = 500


def decode_csv(data: bytes) -> str:
    """Turns the CSV's bytes into text.

    Tries UTF-8 first ("utf-8-sig" also removes the BOM that Excel adds to "CSV UTF-8" files).
    If that fails, the file was saved by Excel as plain "CSV", which on Windows uses cp1252.
    """
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def read_names(data: bytes) -> list[str]:
    """Returns the names from the first column, skipping the header row and empty rows."""
    text = decode_csv(data)

    # csv.reader handles quotes ("Mete, Ritesh"), doubled quotes ("" inside quotes)
    # and line breaks inside quotes - everything the 60-line Java parser did.
    rows = csv.reader(io.StringIO(text))

    next(rows, None)   # skip the header row ("Name"); None = don't crash on an empty file

    names = []
    for row in rows:
        if not row:                 # a completely empty line
            continue
        name = row[0].strip()
        if name:                    # skip rows whose first cell is blank
            names.append(name)

    if not names:
        raise InvalidInputError("The CSV has no names. Put one name per row in the first column, under a header.")

    if len(names) > MAX_RECIPIENTS:
        raise InvalidInputError(
            f"The CSV has {len(names)} names. A maximum of {MAX_RECIPIENTS} certificates can be generated at once."
        )

    return names
