"""Regresiones RC 2 en Chromium. Usa GYMLOG_TEST_URL y Chromium instalado."""
import base64
import json
import os
import re
import shutil
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("GYMLOG_TEST_URL", "http://127.0.0.1:8765/")


def ready(page):
    expect(page.locator('#nav [data-page="home"]')).to_be_visible(timeout=20000)
    if page.evaluate("localStorage.getItem('gymlog_test_privacy_hide') !== '1'"):
        page.locator('#privacyAccept').click()


def start(context):
    page = context.new_page()
    page.goto(BASE, wait_until="domcontentloaded")
    ready(page)
    return page


def settings(page):
    page.locator('header [data-go="settings"]').click()


def read_local(page, key):
    return page.evaluate("key => JSON.parse(localStorage.getItem(key))", key)


def upload(page, data):
    page.locator('#restoreFile').set_input_files({
        "name": "rc2.json", "mimeType": "application/json",
        "buffer": json.dumps(data).encode(),
    })


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True, executable_path=shutil.which("chromium"))
    ctx = browser.new_context(viewport={"width": 320, "height": 720}, is_mobile=True,
                              has_touch=True, accept_downloads=True)
    ctx.add_init_script("""
        const state = {library:[],routines:[{id:'personal',name:'Rutina personal RC2',
          active:true,isTemplate:false,days:[{id:'d',name:'Día',exercises:[]}]}],
          sessions:[{id:'history-rc2',status:'completed',completedAt:'2026-10-15T17:30:00Z',
          routineNameSnapshot:'Rutina personal RC2',dayNameSnapshot:'Día',
          exercises:[{id:'history-ex',exerciseId:'test',exerciseNameSnapshot:'Press',
          sets:[{weight:60,reps:12,completed:true}]}]}],
          activeSession:null,settings:{unit:'kg',backupReminder:{mode:'never',until:0}}};
        if(!sessionStorage.rc2Seeded){
          localStorage.setItem('gymlog_pruebas_db',JSON.stringify(state));
          sessionStorage.rc2Seeded='1';
        }
    """)
    page = start(ctx)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    expect(page).to_have_title('GYM LOG 3.0 RC 2 PRUEBAS')
    expect(page.get_by_text('Siguiente entrenamiento', exact=True)).to_be_visible()
    future = page.locator('.calendar-day.future').first
    selected_date = future.get_attribute('data-calendar-date')
    future.click()
    expect(page.locator('#planDate')).to_have_value(selected_date)
    page.locator('#planRoutine').select_option('personal')
    page.locator('[data-action="add-plan"]').click()
    expect(page.get_by_text(selected_date, exact=True)).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= visualViewport.width+1')
    page.locator('#nav [data-page="home"]').click()
    expect(page.locator(f'[data-calendar-date="{selected_date}"]')).to_have_class(re.compile(r'\bplanned\b'))
    assert page.evaluate('document.documentElement.scrollWidth <= visualViewport.width+1')
    page.locator('#nav [data-page="more"]').click();page.locator('[data-go="nutrition"]').click()
    page.locator('#nutDate').fill('2026-10-15')
    page.locator('#glFoodSearch').fill('Manzana')
    page.get_by_role('button', name='Manzana cruda con piel · 52 kcal/100 g').click()
    page.get_by_role('button', name='Guardar favorito', exact=True).click()
    page.locator('#nutUnit').select_option('unidad')
    page.locator('#nutQty').fill('1')
    page.get_by_role('button', name='Registrar alimento').click()
    key = 'gymlog_test_nutrition_v3_alpha'
    assert read_local(page, key)[0]['qty'] == 182

    page.locator('#nutName').fill('Sin etiqueta')
    page.locator('#nutQty').fill('120')
    page.locator('#nutKcal').fill('0')
    page.get_by_role('button', name='Registrar alimento').click()
    rows = read_local(page, key)
    assert rows[-1]['kcal'] == 0 and rows[-1]['p'] is None
    expect(page.locator('#nutSummary')).to_contain_text('Totales parciales')
    page.get_by_text('Evolución nutricional', exact=True).click()
    expect(page.locator('#nutCharts progress')).to_have_count(28)
    page.locator('#nutDrink').click()
    expect(page.locator('#nutWater')).to_contain_text('250 ml')
    assert page.evaluate('document.documentElement.scrollWidth <= visualViewport.width+1')

    page.once('dialog', lambda dialog: dialog.accept('Desayuno RC2'))
    page.get_by_role('button', name='Guardar combinación', exact=True).click()
    page.locator('#nutDate').fill('2026-12-15')
    page.get_by_text('Repetir una comida', exact=True).click()
    page.locator('#nutRepeatDate').fill('2026-10-15')
    page.locator('#nutRepeat').click()
    expect(page.locator('#nutRepeatStatus')).to_have_text('2 alimentos añadidos.')
    page.locator('#nutRepeat').click()
    expect(page.locator('#nutRepeatStatus')).to_have_text('La comida ya está registrada.')
    page.get_by_text('Combinaciones guardadas', exact=True).click()
    combo = page.get_by_role('button', name='Desayuno RC2 · Desayuno', exact=True)
    combo.click()
    combo.click()
    assert len(read_local(page, key)) == 4

    profile = page.locator('#main > details').filter(has_text='Mi perfil y objetivo nutricional')
    profile.locator('summary').click()
    for field, value in {'weight':'82','height':'179','age':'42'}.items():
        profile.locator(f'[name="{field}"]').fill(value)
    profile.get_by_role("button", name="Guardar perfil y calcular objetivo").click()
    page.locator('header [data-go="more"]').click()
    page.locator('#main [data-go="body"]').click()
    page.locator('#body-weight').fill('82')
    page.locator('[data-action="body-add"]').click()
    expect(page.locator('#main')).to_contain_text('Peso (kg): 82')
    image = page.evaluate("document.createElement('canvas').toDataURL('image/png').split(',')[1]")
    page.locator('#photoFile').set_input_files({
        "name":"avance.png", "mimeType":"image/png", "buffer":base64.b64decode(image),
    })
    page.locator('[data-action="photo-add"]').click()
    expect(page.locator('[data-action="photo-delete"]')).to_have_count(1)

    settings(page)
    backup = page.locator('[data-action="backup"]')
    backup.locator('xpath=ancestor::details[1]/summary').click()
    page.once('dialog',lambda dialog:dialog.accept())
    with page.expect_download() as downloaded:
        backup.click()
    with open(downloaded.value.path(), encoding='utf-8') as file:
        data = json.load(file)
    assert len(data['nutrition']['entries']) == 4
    assert len(data['photos']) == len(data['measurements']) == 1
    assert data['nutrition']['profile']['weight'] == '82'
    assert data['nutrition']['favorites'][0]['name'] == 'Manzana cruda con piel'
    assert data['sessions'][0]['exercises'][0]['sets'][0]['weight'] == 60
    assert any(r['id'] == 'personal' for r in data['routines'])

    other = browser.new_context(viewport={"width": 390, "height": 844})
    restore = start(other)
    settings(restore)
    messages = []
    def accept(dialog):
        messages.append(dialog.message)
        dialog.accept()
    restore.on('dialog', accept)
    bad = {**data, 'nutrition': {**data['nutrition'], 'entries': [{'id': 'invalid'}]}}
    upload(restore, bad)
    restore.wait_for_function("!document.querySelector('#restoreFile').value")
    assert any('Datos nutricionales no válidos' in message for message in messages)
    assert read_local(restore, key) is None
    upload(restore, data)
    expect(restore.locator('#nav [data-page="home"]')).to_have_attribute('aria-current', 'page')
    assert read_local(restore, key) == data['nutrition']['entries']
    settings(restore)
    upload(restore, data)
    expect(restore.locator('#nav [data-page="home"]')).to_have_attribute('aria-current', 'page')
    assert len(read_local(restore, key)) == 4
    restore.locator('header [data-go="more"]').click()
    restore.locator('#main [data-go="body"]').click()
    expect(restore.locator('[data-action="photo-delete"]')).to_have_count(1)
    expect(restore.locator('#main')).to_contain_text('Peso (kg): 82')
    settings(restore)
    restore.remove_listener('dialog', accept)
    def replace(dialog):
        if dialog.message.startswith('¿Fusionar'):
            dialog.dismiss()
        else:
            dialog.accept()
    restore.on('dialog', replace)
    upload(restore, data)
    expect(restore.locator('#nav [data-page="home"]')).to_have_attribute('aria-current', 'page')
    assert read_local(restore, key) == data['nutrition']['entries']

    page.evaluate("navigator.serviceWorker.ready")
    page.wait_for_function("!!navigator.serviceWorker.controller")
    ctx.set_offline(True)
    page.reload(wait_until='domcontentloaded')
    ready(page)
    page.locator('#nav [data-page="more"]').click();page.locator('[data-go="nutrition"]').click()
    page.locator('#glFoodSearch').fill('Lentejas')
    expect(page.get_by_role('button', name='Lentejas cocidas sin sal · 116 kcal/100 g')).to_be_visible()
    assert not errors, errors
    legacy = browser.new_context(viewport={"width": 390, "height": 844},
                                 service_workers="block")
    prior = legacy.new_page()
    prior.goto(BASE + 'manifest.webmanifest')
    active = {
        'id': 'interrupted', 'routineId': 'personal', 'dayId': 'd', 'status': 'active',
        'routineNameSnapshot': 'Rutina personal RC2', 'dayNameSnapshot': 'Día',
        'startedAt': '2026-10-15T17:30:00Z', 'weightUnit': 'lb', 'exercises': [
            {'id': 'legacy-ex', 'exerciseId': 'press', 'name': 'Press', 'metric': 'reps',
             'sets': [{'id': 'legacy-set', 'weight': 135, 'reps': 8, 'completed': False}]}
        ],
    }
    prior.evaluate("""data => new Promise((resolve,reject) => {
        const open = indexedDB.open('gymlog-pruebas-v2',1);
        open.onupgradeneeded = () => open.result.createObjectStore('records');
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
            const db = open.result;
            const tx = db.transaction('records','readwrite');
            tx.objectStore('records').put({raw:JSON.stringify(data),revision:7},'current');
            tx.oncomplete = () => { db.close(); resolve(); };
            tx.onabort = () => reject(tx.error);
        };
    })""", {**data, 'activeSession': active})
    resumed = start(legacy)
    resumed.locator('#quickResume').click()
    expect(resumed.get_by_label('Peso serie 1')).to_have_value('135')
    expect(resumed.get_by_label('Repeticiones serie 1')).to_have_value('8')
    expect(resumed.get_by_label('Peso serie 1')).to_have_attribute('inputmode','decimal')
    expect(resumed.get_by_label('Repeticiones serie 1')).to_have_attribute('inputmode','numeric')
    expect(resumed.locator('.sethead')).to_contain_text('Peso (lb)')
    expect(resumed.locator('.gl-sticky-exercise')).to_have_css('position','sticky')
    resumed.reload()
    ready(resumed)
    resumed.locator('#quickResume').click()
    expect(resumed.get_by_label('Peso serie 1')).to_have_value('135')
    print('RC2 Chromium: móvil de 320 px, diario, cantidades, omisiones, combinaciones, copia con fotos, restauración, sesión interrumpida y PWA offline OK')
    browser.close()
