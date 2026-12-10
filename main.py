from typing import Annotated

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from validation import InvalidInputError, validate_csv, validate_settings, validate_template

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")


# ---------- Error handling ----------
# Readable names for the form fields, used in error messages
FIELD_LABELS = {
    "template": "Template image",
    "csv": "CSV file",
    "font": "Font",
    "fontSize": "Font size",
    "fontColor": "Text colour",
}


@app.exception_handler(InvalidInputError)
async def handle_invalid_input(request: Request, error: InvalidInputError):
    # Our own checks failed: send the message as plain text, shown in the red box
    return PlainTextResponse(str(error), status_code=400)


@app.exception_handler(RequestValidationError)
async def handle_bad_form(request: Request, error: RequestValidationError):
    # FastAPI's automatic checks failed (missing field, "abc" for a number...)
    problem = error.errors()[0]          # report the first problem only
    field = problem["loc"][-1]           # e.g. "fontSize"

    if field in ("nameX", "nameY"):
        message = "Click on the template to choose where the name goes."
    elif problem["type"] == "missing":
        message = f"{FIELD_LABELS.get(field, field)} is required."
    else:
        message = f"{FIELD_LABELS.get(field, field)} has an invalid value."
    return PlainTextResponse(message, status_code=400)


# ---------- Pages ----------
@app.get("/")
def landing_page():
    return FileResponse("static/index.html")


@app.get("/app")
def editor_page():
    return FileResponse("static/app.html")


@app.get("/import")
def import_page():
    return FileResponse("static/import.html")   # design only - built in Phase 1


@app.get("/verify")
def verify_page():
    return FileResponse("static/verify.html")   # design only - built in Phase 2


# ---------- API ----------
@app.post("/save")
async def save(
    template: Annotated[UploadFile, File()],
    csv_file: Annotated[UploadFile, File(alias="csv")],
    font: Annotated[str, Form()],
    font_size: Annotated[int, Form(alias="fontSize")],
    name_x: Annotated[int, Form(alias="nameX")],
    name_y: Annotated[int, Form(alias="nameY")],
    font_color: Annotated[str, Form(alias="fontColor")] = "#000000",
    bold: Annotated[bool, Form()] = False,
    italic: Annotated[bool, Form()] = False,
):
    template_bytes = await template.read()
    csv_bytes = await csv_file.read()

    # Each check raises InvalidInputError if something is wrong; the handler above replies.
    width, height = validate_template(template.filename, template.content_type, template_bytes)
    validate_csv(csv_file.filename, csv_file.content_type, csv_bytes)
    validate_settings(font, font_size, name_x, name_y, font_color, width, height)

    # Everything is valid. (Step 6 will draw certificates here; for now, report what we got.)
    return {
        "template": {"filename": template.filename, "width": width, "height": height, "size_bytes": len(template_bytes)},
        "csv": {"filename": csv_file.filename, "type": csv_file.content_type, "size_bytes": len(csv_bytes)},
        "font": font,
        "font_size": font_size,
        "position": {"x": name_x, "y": name_y},
        "font_color": font_color,
        "bold": bold,
        "italic": italic,
    }
