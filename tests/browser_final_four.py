"""Closing regressions: one-tap recording, no empty history, clear groups and offline QR."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('GYMLOG_TEST_URL', 'http://127.0.0.1:8765/')
ROUTINE = next(r for r in json.loads(Path('data/routines.json').read_text()) if r['id']=='v9qglsh2mw4twqx2')
DAY = ROUTINE['days'][0]

def state(page):
    return page.evaluate("""() => new Promise((ok,no)=>{
      const req=indexedDB.open('gymlog-v3-test-db',1);
      req.onerror=()=>no(req.error);
      req.onsuccess=()=>{const d=req.result,tx=d.transaction('records','readonly'),read=tx.objectStore('records').get('current');
        read.onsuccess=()=>{d.close();ok(JSON.parse(read.result.raw))}; read.onerror=()=>no(read.error)}
    })""")

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
    for width in (390,1280):
        ctx=browser.new_context(viewport={'width':width,'height':750},is_mobile=width<600,has_touch=width<600)
        page=ctx.new_page()
        page.goto(BASE,wait_until='domcontentloaded')
        nav=page.locator('#nav')
        nav.locator('[data-page="routines"]').wait_for()
        if page.locator('#privacyHide').count():page.locator('#privacyHide').click()

        # The QR must work before the user has ever opened the sharing panel online.
        if width==390:
            page.wait_for_function('navigator.serviceWorker.controller!==null',timeout=30000)
            qr_path='assets/share-gymlog-qr.png'
            assert page.evaluate('async path=>Boolean(await caches.match(new URL(path,location).href))',qr_path)
            ctx.set_offline(True)
            page.get_by_role('button',name='Compartir GYM LOG',exact=True).click()
            dialog=page.get_by_role('dialog',name='Compartir GYM LOG')
            qr=dialog.get_by_role('img',name='Código QR para abrir GYM LOG')
            assert qr.evaluate('async im=>{await im.decode();return im.naturalWidth}')==370
            dialog.get_by_role('button',name='Cerrar',exact=True).click()

        nav.locator('[data-page="routines"]').click()
        page.locator(f'[data-action="choose-start"][data-id="{ROUTINE["id"]}"]').click()
        page.locator(f'[data-action="start-day"][data-day="{DAY["id"]}"]').click()
        if page.locator('#adClose').count():page.locator('#adClose').click()
        exercise=page.locator('[data-session-exercise]').first
        finish=page.locator('[data-action="finish-session"]')
        alerts=[]
        def accept(dialog):
            alerts.append(dialog.message)
            dialog.accept()
        page.on('dialog',accept)
        before=state(page)['activeSession']['id']
        finish.click()
        assert alerts[-1]=='Registra al menos una serie antes de finalizar.'
        assert not state(page)['sessions']
        assert state(page)['activeSession']['id']==before

        exercise.get_by_text('Técnicas avanzadas',exact=True).click()
        expect(exercise.get_by_role('button',name='Superserie (2 ejercicios)')).to_be_visible()
        expect(exercise.get_by_role('button',name='Triserie (3 ejercicios)')).to_be_visible()
        expect(exercise.get_by_text('Agrupa este ejercicio y los siguientes.',exact=False)).to_be_visible()
        exercise.get_by_text('Técnicas avanzadas',exact=True).click()

        row=exercise.locator('.setrow').first
        weight=row.locator('[data-set-field="weight"]')
        reps=row.locator('[data-set-field="reps"]')
        weight.fill('40');weight.press('Tab')
        page.wait_for_function('!document.body.inert')
        reps.fill('12')
        # Actual touch/click, no Tab or synthetic blur before pressing Hecha.
        done=row.locator('[data-action="toggle-set"]')
        done.tap() if width<600 else done.click()
        expect(done).to_have_text('✓')
        series=state(page)['activeSession']['exercises'][0]['sets'][0]
        assert series['completed'] and series['weight']==40 and series['reps']==12
        finish.click()
        expect(page.get_by_text('Entrenamiento guardado',exact=True)).to_be_visible()
        saved=state(page)
        assert not saved['activeSession'] and len(saved['sessions'])==1
        assert saved['sessions'][0]['exercises'][0]['sets'][0]['completed']
        ctx.close()
    browser.close()
print('Primer toque, bloqueo de entreno vacío, técnicas y QR offline: comprobados.')
