"""Generate and inspect the workout-progress PDF in the browser."""
import json, os, tempfile
from pathlib import Path
from pypdf import PdfReader
from playwright.sync_api import expect, sync_playwright

BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
session={
 "id":"pdf-session-1","status":"completed","startedAt":"2026-12-10T17:00:00.000Z",
 "completedAt":"2026-12-10T18:00:00.000Z","routineNameSnapshot":"Torso","dayNameSnapshot":"Día A","weightUnit":"kg",
 "exercises":[
  {"id":"press","name":"Press de pecho","sets":[
   {"id":"press-1","completed":True,"weight":40,"reps":12,"type":"normal"},
   {"id":"press-2","completed":True,"weight":42.5,"reps":10,"type":"drop","drops":[{"weight":30,"reps":8}],"rir":1},
   {"id":"press-w","completed":True,"weight":20,"reps":5,"type":"warmup"}]},
  {"id":"row","name":"Jalón al pecho","sets":[{"id":"row-1","completed":True,"weight":50,"reps":10,"type":"normal"}]}
 ]}
initial={"version":1,"library":[],"routines":[],"sessions":[session],"settings":{"unit":"kg"}}
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 context=browser.new_context(viewport={"width":390,"height":820},is_mobile=True,has_touch=True,service_workers="block",accept_downloads=True)
 context.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(initial))+");")
 page=context.new_page()
 page.goto(BASE)
 page.locator('#nav [data-page="home"]').wait_for()
 if page.locator('#privacyHide').count(): page.locator('#privacyHide').click()
 page.get_by_role('button',name='Ver historial',exact=True).click()
 expect(page.locator('.gl-progress-export')).to_be_visible()
 with page.expect_download() as download_info:
  page.locator('[data-action="export-progress-pdf"][data-period="7"]').click()
 download=download_info.value
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/download.suggested_filename
  download.save_as(path)
  reader=PdfReader(str(path))
  assert len(reader.pages)>=1
  extracted="\\n".join(p.extract_text() or "" for p in reader.pages)
  for value in ["GYM LOG","Torso","Día A","Press de pecho","40 kg","12 rep","42.5 kg","Reducción: 30 kg × 8 rep","Jalón al pecho"]:
   assert value in extracted, (value,extracted)
  page.locator('.gl-progress-export details summary').click()
  page.locator('#progressPdfFrom').fill('2026-12-10')
  page.locator('#progressPdfTo').fill('2026-12-10')
  with page.expect_download() as custom_info:
   page.locator('[data-action="export-progress-pdf"][data-period="custom"]').click()
  custom=custom_info.value
  custom_path=Path(tmp)/custom.suggested_filename
  custom.save_as(custom_path)
  custom_reader=PdfReader(str(custom_path))
  assert len(custom_reader.pages)>=1
  assert "Press de pecho" in "\\n".join(p.extract_text() or "" for p in custom_reader.pages)
 context.close()
 browser.close()
print("PDF de 7 días y periodo personalizado descargados y verificados con pypdf.")
