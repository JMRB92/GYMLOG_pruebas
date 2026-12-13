"""Chromium: validación funcional local; no confirma disponibilidad de imágenes externas."""
import os,json
from playwright.sync_api import sync_playwright,expect
URL=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'),args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    # Deliberately simulate external network failure; no claims of external media playback.
    ctx.route('https://tamadu.app/**',lambda r:r.abort())
    fixture={'library':[],'routines':[{'id':'personal-r14','name':'Personal','active':True,'isTemplate':False,'days':[{'id':'d1','name':'Día','exercises':[]}]}],'sessions':[{'id':'history-r14','status':'completed','completedAt':'2026-10-15T17:30:00Z','routineNameSnapshot':'Personal','dayNameSnapshot':'Día','exercises':[{'id':'e1','exerciseId':'tamadu-129','exerciseNameSnapshot':'Press','sets':[{'weight':60,'reps':10,'completed':True}]}]}],'activeSession':None,'settings':{'unit':'kg','backupReminder':{'mode':'never','until':0}}}
    ctx.add_init_script("if(!localStorage.getItem('gymlog_pruebas_db'))localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(fixture))+");")
    page=ctx.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(URL,wait_until='domcontentloaded');expect(page.locator('#nav [data-page="library"]')).to_be_visible(timeout=20000)
    if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
    page.locator('#nav [data-page="library"]').click();page.locator('#libTechnogym').click();expect(page.get_by_text('85 ejercicios · 1–24 de 85',exact=True)).to_be_visible()
    page.locator('#libSearch').fill('MNFP');expect(page.locator('.gl-library-card')).to_have_count(1)
    page.locator('button.exercise-open[data-exercise-id="technogym-chest-press"]').click();expect(page.locator('#exerciseDetailBackdrop')).to_be_visible();expect(page.locator('#exerciseDetailBackdrop')).to_contain_text('Otros modelos compatibles');expect(page.locator('#exerciseDetailBackdrop')).to_contain_text('MNFP');expect(page.locator('#exerciseDetailBackdrop')).to_contain_text('CC BY-SA 4.0');assert page.locator('#exerciseDetailImage').evaluate('async img=>{await img.decode();return img.naturalWidth>0}');page.get_by_text('Otros modelos compatibles',exact=False).click();expect(page.get_by_alt_text('Imagen de la máquina · Chest Press',exact=True).first).to_be_visible();expect(page.get_by_alt_text('Imagen de ejecución · Chest Press Artis',exact=True)).to_be_visible();expect(page.get_by_role('link',name='Ver ejecución en YouTube')).to_have_attribute('href','https://www.youtube.com/watch?v=EzjXwcOaX84');expect(page.locator('#exerciseDetailBackdrop iframe, #exerciseDetailBackdrop video')).to_have_count(0);page.locator('#exerciseDetailClose').click()
    page.locator('#libSearch').fill('');page.locator('#libEquipment').select_option('Polea');expect(page.locator('.gl-library-card')).not_to_have_count(0)
    page.locator('#libEquipment').select_option('Todos');page.locator('#libGroup').select_option('Pectorales');expect(page.locator('.gl-library-card')).not_to_have_count(0)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    data=page.evaluate("""() => new Promise((resolve,reject)=>{const req=indexedDB.open('gymlog-v3-test-db',1);req.onerror=()=>reject(req.error);req.onsuccess=()=>{const db=req.result;const tx=db.transaction('records','readonly');const read=tx.objectStore('records').get('current');tx.oncomplete=()=>{db.close();resolve(JSON.parse(read.result.raw))}}})""")
    assert any(r['id']=='personal-r14' for r in data['routines']);assert next(s for s in data['sessions'] if s['id']=='history-r14')['exercises'][0]['sets'][0]['weight']==60;assert not errors,errors
    print('Chromium: Regresión de las fichas R14 dentro de las 85 fichas publicadas, filtros marca/modelo/material/grupo, detalle, licencia, historial y diseño móvil: OK. Red externa bloqueada deliberadamente.')
    browser.close()
