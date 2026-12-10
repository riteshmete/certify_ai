// ---------- 1. Find the elements we need on the page ----------
const form = document.getElementById("certForm");
const templateInput = document.getElementById("templateInput");
const csvInput = document.getElementById("csvInput");
const placeholder = document.getElementById("placeholder");
const previewBox = document.getElementById("previewBox");
const preview = document.getElementById("preview");
const marker = document.getElementById("marker");
const nameX = document.getElementById("nameX");
const nameY = document.getElementById("nameY");
const positionText = document.getElementById("positionText");
const templateSize = document.getElementById("templateSize");
const csvName = document.getElementById("csvName");
const tipText = document.getElementById("tipText");
const fontSize = document.getElementById("fontSize");
const sizeValue = document.getElementById("sizeValue");
const fontColor = document.getElementById("fontColor");
const errorBox = document.getElementById("errorBox");
const submitBtn = document.getElementById("submitBtn");

function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
}

function clearError() {
    errorBox.hidden = true;
}

// ---------- 2. Small display updates ----------
// Show the font size next to the slider while you drag it
fontSize.addEventListener("input", function () {
    sizeValue.textContent = fontSize.value + " pt";
});

// A colour swatch just copies its colour into the real colour input
document.querySelectorAll(".swatch").forEach(function (swatch) {
    swatch.addEventListener("click", function () {
        fontColor.value = swatch.dataset.color;
    });
});

// Show the chosen CSV's file name in the sidebar
csvInput.addEventListener("change", function () {
    const file = csvInput.files[0];
    csvName.textContent = file ? file.name : "No CSV yet";
});

// ---------- 3. When a template is chosen, show it as a preview ----------
templateInput.addEventListener("change", function () {
    const file = templateInput.files[0];
    if (!file) return;

    preview.src = URL.createObjectURL(file);   // a temporary local URL for the file
    placeholder.hidden = true;
    previewBox.hidden = false;

    // A new template means the old position no longer applies
    nameX.value = "";
    nameY.value = "";
    marker.hidden = true;
    positionText.textContent = "click the template";
    tipText.textContent = "“Click anywhere on the certificate to drop {name}!”";
});

// Once the image has loaded we know its real size
preview.addEventListener("load", function () {
    templateSize.textContent = preview.naturalWidth + " × " + preview.naturalHeight + " px";
});

// ---------- 4. Click on the image -> position in REAL image pixels ----------
preview.addEventListener("click", function (event) {
    // Where you clicked, in pixels of the image as shown on screen
    const shownX = event.offsetX;
    const shownY = event.offsetY;

    // The image is usually shrunk to fit the page, so scale up to its real size.
    // Example: real width 2000px, shown 500px wide -> scale 4, a click at 100 -> 400.
    const scaleX = preview.naturalWidth / preview.clientWidth;
    const scaleY = preview.naturalHeight / preview.clientHeight;

    nameX.value = Math.round(shownX * scaleX);
    nameY.value = Math.round(shownY * scaleY);
    positionText.textContent = "X " + nameX.value + ", Y " + nameY.value;
    tipText.textContent = "“Nice spot! Hit Generate when ready.”";

    // Put the marker where you clicked (in screen pixels)
    marker.style.left = shownX + "px";
    marker.style.top = shownY + "px";
    marker.hidden = false;
    clearError();
});

// ---------- 5. Send everything to FastAPI and download the ZIP ----------
form.addEventListener("submit", async function (event) {
    event.preventDefault();   // stop the browser's normal page reload

    if (nameX.value === "") {
        showError("Click on the template to choose where the name goes.");
        return;
    }

    clearError();
    submitBtn.disabled = true;
    submitBtn.textContent = "Generating...";

    try {
        // FormData collects every input with a "name" - the same fields FastAPI reads
        const response = await fetch("/save", { method: "POST", body: new FormData(form) });

        if (!response.ok) {
            showError(await response.text());   // the backend's error message
            return;
        }

        // Success: the response body is the ZIP file. Make a link to it and click it.
        const zip = await response.blob();
        const link = document.createElement("a");
        link.href = URL.createObjectURL(zip);
        link.download = "certificates.zip";
        link.click();
        URL.revokeObjectURL(link.href);
    } catch (error) {
        showError("Could not reach the server: " + error.message);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Generate Certificates ↗";
    }
});
