// ---------- 1. Find the elements we need on the page ----------
const form = document.getElementById("certForm");
const templateInput = document.getElementById("templateInput");
const preview = document.getElementById("preview");
const marker = document.getElementById("marker");
const nameX = document.getElementById("nameX");
const nameY = document.getElementById("nameY");
const positionText = document.getElementById("positionText");
const errorBox = document.getElementById("errorBox");
const submitBtn = document.getElementById("submitBtn");

function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
}

function clearError() {
    errorBox.hidden = true;
}

// ---------- 2. When a template is chosen, show it as a preview ----------
templateInput.addEventListener("change", function () {
    const file = templateInput.files[0];
    if (!file) return;

    preview.src = URL.createObjectURL(file);   // a temporary local URL for the file
    preview.hidden = false;

    // A new template means the old position no longer applies
    nameX.value = "";
    nameY.value = "";
    marker.hidden = true;
    positionText.textContent = "click on the image";
});

// ---------- 3. Click on the image -> position in REAL image pixels ----------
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

    // Put the dot where you clicked (in screen pixels)
    marker.style.left = shownX + "px";
    marker.style.top = shownY + "px";
    marker.hidden = false;
    clearError();
});

// ---------- 4. Send everything to FastAPI and download the ZIP ----------
form.addEventListener("submit", async function (event) {
    event.preventDefault();   // stop the browser's normal page reload

    if (nameX.value === "") {
        showError("Click on the image to choose where the name goes.");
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
        submitBtn.textContent = "Generate Certificates";
    }
});
