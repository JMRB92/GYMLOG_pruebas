"""Exercise the Progreso > Descargar progreso PDF flow in Chromium."""
import json, os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from pypdf import PdfReader
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("GYMLOG_TEST_URL", "http://127.0.0.1:8765/")
PDF_SESSION_DATE = (datetime.now(timezone.utc) - timedelta(days=2)).date().isoformat()
PDF_SESSION_START = f"{PDF_SESSION_DATE}T17:00:00.000Z"
PDF_SESSION_END = f"{PDF_SESSION_DATE}T18:00:00.000Z"
SESSION = {
    "id": "pdf-session-1",
    "status": "completed",
    "startedAt": PDF_SESSION_START,
    "completedAt": PDF_SESSION_END,
    "routineNameSnapshot": "Torso",
    "dayNameSnapshot": "Día A",
    "weightUnit": "kg",
    "exercises": [
        {"id": "press", "name": "Press de pecho", "sets": [
            {"id": "press-1", "completed": True, "weight": 40, "reps": 12, "type": "normal"},
            {"id": "press-2", "completed": True, "weight": 42.5, "reps": 10, "type": "drop",
             "drops": [{"weight": 30, "reps": 8}], "rir": 1},
            {"id": "press-w", "completed": True, "weight": 20, "reps": 5, "type": "warmup"},
        ]},
        {"id": "row", "name": "Jalón al pecho", "sets": [
            {"id": "row-1", "completed": True, "weight": 50, "reps": 10, "type": "normal"},
        ]},
    ],
}
INITIAL = {"version": 1, "library": [], "routines": [], "sessions": [SESSION],
           "settings": {"unit": "kg"}}


def download_and_check(page, button, destination, expected_text):
    with page.expect_download() as info:
        button.click()
    download = info.value
    path = destination / download.suggested_filename
    download.save_as(path)
    reader = PdfReader(str(path))
    assert len(reader.pages) >= 1, f"PDF vacío: {download.suggested_filename}"
    extracted = "\\n".join(p.extract_text() or "" for p in reader.pages)
    for value in expected_text:
        assert value in extracted, (value, extracted)
    return path


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        headless=True,
        executable_path=os.environ.get("GYMLOG_CHROMIUM_PATH"),
    )
    context = browser.new_context(
        viewport={"width": 390, "height": 820},
        is_mobile=True,
        has_touch=True,
        service_workers="block",
        accept_downloads=True,
    )
    context.add_init_script(
        "if(localStorage.getItem('gymlog_pruebas_db')===null)"
        "localStorage.setItem('gymlog_pruebas_db'," + json.dumps(json.dumps(INITIAL)) + ");"
    )
    page = context.new_page()
    page.goto(BASE)
    page.locator('#nav [data-page="home"]').wait_for()
    if page.locator("#privacyHide").count():
        page.locator("#privacyHide").click()

    page.locator('#nav [data-page="progress"]').click()
    expect(page.get_by_text("Progreso", exact=True).first).to_be_visible()
    tabs = page.locator(".gl-progress-tabs [data-prog-tab]")
    expect(tabs).to_have_count(5)
    labels = [label.strip() for label in tabs.all_text_contents()]
    assert labels == ["Resumen", "Músculos", "Ejercicios", "Récords", "Descargar progreso"], labels
    records_box = tabs.nth(3).bounding_box()
    download_box = tabs.nth(4).bounding_box()
    assert records_box and download_box, "Las pestañas Récords y Descargar progreso deben estar renderizadas"
    assert download_box["x"] >= records_box["x"] + records_box["width"] - 1, (
        "Descargar progreso debe aparecer inmediatamente después de Récords",
        records_box, download_box,
    )

    tabs.nth(4).scroll_into_view_if_needed()
    tabs.nth(4).click()
    panel = page.locator(".gl-progress-export")
    expect(panel).to_be_visible()
    expect(panel.get_by_text("Descargar progreso en PDF")).to_be_visible()
    for period, label in [("7", "Últimos 7 días"), ("30", "Últimos 30 días")]:
        expect(panel.locator(f'[data-action="export-progress-pdf"][data-period="{period}"]')).to_have_text(label)
    expect(panel.locator("#progressPdfFrom")).to_be_visible()
    expect(panel.locator("#progressPdfTo")).to_be_visible()
    expect(panel.locator('[data-action="export-progress-pdf"][data-period="custom"]')).to_be_visible()

    Path("artifacts").mkdir(exist_ok=True)
    page.screenshot(path="artifacts/progress-download-tab.png", full_page=True)

    expected = [
        "GYM LOG", "Torso", "Día A", "Press de pecho", "40 kg", "12 rep",
        "42.5 kg", "Reducción: 30 kg × 8 rep", "Jalón al pecho",
    ]
    with TemporaryDirectory() as tmp:
        destination = Path(tmp)
        download_and_check(
            page,
            panel.locator('[data-action="export-progress-pdf"][data-period="7"]'),
            destination,
            expected,
        )
        download_and_check(
            page,
            panel.locator('[data-action="export-progress-pdf"][data-period="30"]'),
            destination,
            expected,
        )
        page.locator("#progressPdfFrom").fill(PDF_SESSION_DATE)
        page.locator("#progressPdfTo").fill(PDF_SESSION_DATE)
        download_and_check(
            page,
            panel.locator('[data-action="export-progress-pdf"][data-period="custom"]'),
            destination,
            expected,
        )

    context.close()
    browser.close()

print("Progreso > Descargar progreso: pestaña y orden visual correctos; PDF 7 días, 30 días y periodo personalizado descargados y verificados con pypdf.")
