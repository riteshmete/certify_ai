from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")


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

    return {
        "template": {"filename": template.filename, "type": template.content_type, "size_bytes": len(template_bytes)},
        "csv": {"filename": csv_file.filename, "type": csv_file.content_type, "size_bytes": len(csv_bytes)},
        "font": font,
        "font_size": font_size,
        "position": {"x": name_x, "y": name_y},
        "font_color": font_color,
        "bold": bold,
        "italic": italic,
    }
