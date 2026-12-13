"""Regresiones RC 2 en Chromium. Usa GYMLOG_TEST_URL y Chromium instalado."""
import base64
import json
import os
import re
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
    page.locator('#nav [data-page="more"]').click()
    page.locator('[data-go="exchange"]').click()


def read_local(page, key):
    return page.evaluate("key => JSON.parse(localStorage.getItem(key))", key)


def upload(page, data):
    page.locator('#restoreFile').set_input_files({
        "name": "rc2.json", "mimeType": "application/json",
        "buffer": json.dumps(data).encode(),
    })


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True, executable_path=os.environ.get("GYMLOG_CHROMIUM_PATH"))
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
    expect(page).to_have_title('GYM LOG 3.0 RC 3 PRUEBAS')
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
    key = 'gymlog_test_nutrition_v3_alpha'
    historical = [{'id':str(i),'date':'2026-10-15','name':'Manzana','meal':'Desayuno','qty':182,'kcal':95,'p':0.5,'c':25,'f':0.3} for i in range(4)]
    page.evaluate("(rows)=>localStorage.setItem('gymlog_test_nutrition_v3_alpha',JSON.stringify(rows))",historical)
    page.locator('#nav [data-page="more"]').click()
    expect(page.locator('[data-go="nutrition"]')).to_have_count(0)
    page.locator('#nav [data-page="water"]').click()
    expect(page.locator('#nutForm')).to_have_count(0)
    expect(page.locator('[data-water-total]')).to_be_visible()
    page.get_by_role('button', name='200 ml Vaso pequeño').click()
    expect(page.locator('[data-water-total]')).to_have_text('0,2 L hoy')
    page.locator('[data-water-undo]').click()
    expect(page.locator('[data-water-total]')).to_have_text('0 L hoy')
    assert read_local(page,key)==historical
    page.locator('#nav [data-page="progress"]').click()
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
    page.once('dialog',lambda dialog:dialog.accept())
    with page.expect_download() as downloaded:
        backup.click()
    with open(downloaded.value.path(), encoding='utf-8') as file:
        data = json.load(file)
    assert len(data['nutrition']['entries']) == 4
    assert len(data['photos']) == len(data['measurements']) == 1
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
    restore.locator('#nav [data-page="progress"]').click()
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
    settings(restore)
    upload(restore, {**data, 'nutrition': {**data['nutrition'], 'entries': None}})
    expect(restore.locator('#nav [data-page="home"]')).to_have_attribute('aria-current', 'page')
    assert read_local(restore, key) == data['nutrition']['entries']

    page.evaluate("navigator.serviceWorker.ready")
    page.wait_for_function("!!navigator.serviceWorker.controller")
    ctx.set_offline(True)
    page.reload(wait_until='domcontentloaded')
    ready(page)
    page.locator('#nav [data-page="water"]').click()
    expect(page.locator('[data-water-total]')).to_be_visible()
    assert read_local(page,key)==historical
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
    resumed_errors = []
    resumed.on('pageerror', lambda error: resumed_errors.append(str(error)))
    resumed.locator('.gl-sticky-exercise-name').click()
    assert not resumed_errors, resumed_errors
    resumed.get_by_text('Vincular con ejercicio del catálogo', exact=True).click()
    resumed.get_by_role('button', name='Solo Technogym').click()
    expect(resumed.locator('#linkExerciseStatus')).to_have_text('24 de 72 ejercicios')
    resumed.get_by_label('Material', exact=True).select_option('Polea')
    expect(resumed.locator('#linkExerciseResults button')).not_to_have_count(0)
    resumed.get_by_label('Material', exact=True).select_option('')
    resumed.get_by_role('button', name='Solo Technogym').click()
    resumed.get_by_label('Grupo muscular', exact=True).select_option('Pectorales')
    expect(resumed.locator('#linkExerciseResults button').first).to_be_visible()
    resumed.get_by_label('Buscar ejercicio', exact=True).fill('press de banca')
    reference = resumed.locator('#linkExerciseResults button').first
    expect(reference.locator('img')).to_have_attribute('src', re.compile(r'.+'))
    expect(reference.locator('small')).not_to_be_empty()
    reference_name = reference.locator('strong').inner_text()
    reference.click()
    expect(resumed.locator('#exerciseDetailBackdrop')).to_contain_text('Vinculado a: ' + reference_name)
    resumed.reload()
    ready(resumed)
    resumed.locator('#quickResume').click()
    expect(resumed.get_by_label('Peso serie 1')).to_have_value('135')
    resumed_errors = []
    resumed.on('pageerror', lambda error: resumed_errors.append(str(error)))
    resumed.locator('.gl-sticky-exercise-name').click()
    assert not resumed_errors, resumed_errors
    resumed.get_by_text('Cambiar vinculación', exact=True).click()
    expect(resumed.locator('#exerciseDetailBackdrop')).to_contain_text('Vinculado a: ' + reference_name)
    exercise_id = resumed.evaluate("""() => new Promise(resolve => {
        const open = indexedDB.open('gymlog-v3-test-db', 1);
        open.onsuccess = () => {
            const db = open.result;
            const tx = db.transaction('records', 'readonly');
            const read = tx.objectStore('records').get('current');
            tx.oncomplete = () => {
                db.close();
                resolve(JSON.parse(read.result.raw).activeSession.exercises[0].exerciseId);
            };
        };
    })""")
    assert exercise_id == 'press'
    print('RC3 Chromium: móvil de 320 px, historial nutricional, vinculación persistente, copia con fotos, restauración, sesión interrumpida y PWA offline OK')
    browser.close()
