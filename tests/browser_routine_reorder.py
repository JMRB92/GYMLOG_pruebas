"""Exercise reordering in the deployed Pages app, including bounds and saved order."""
import json, os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('GYMLOG_TEST_URL', 'http://127.0.0.1:8765/')
KEY = os.environ.get('GYMLOG_LEGACY_KEY', 'gymlog_pruebas_db')
DB_NAME = os.environ.get('GYMLOG_DB_NAME', 'gymlog-v3-test-db')
TEMPLATE_ID = 'v9qglsh2mw4twqx2'
template = next(r for r in json.loads(Path('data/routines.json').read_text()) if r['id'] == TEMPLATE_ID)
fixture = {'version': 1, 'library': [], 'routines': [], 'sessions': [],
           'settings': {'unit': 'kg', 'backupReminder': {'mode': 'never', 'until': 0}}}

read_state = """name => new Promise((resolve, reject) => {
 const req = indexedDB.open(name, 1);
 req.onerror = () => reject(req.error);
 req.onsuccess = () => {
  const db = req.result, tx = db.transaction('records', 'readonly');
  const record = tx.objectStore('records').get('current');
  record.onsuccess = () => { db.close(); resolve(JSON.parse(record.result.raw)); };
  record.onerror = () => reject(record.error);
 };
})"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
    for width in (320, 360, 390, 430, 1280):
        context = browser.new_context(viewport={'width': width, 'height': 850},
                                      is_mobile=width < 600, has_touch=width < 600,
                                      service_workers='block')
        context.add_init_script(
            f"if(localStorage.getItem({json.dumps(KEY)})===null)"
            f"localStorage.setItem({json.dumps(KEY)},{json.dumps(json.dumps(fixture))});"
        )
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(BASE, wait_until='networkidle')
        page.locator('#nav [data-page="routines"]').wait_for()
        if page.locator('#privacyHide').count():
            page.locator('#privacyHide').click()
        elif page.locator('#privacyAccept').count():
            page.locator('#privacyAccept').click()
        page.locator('#nav [data-page="routines"]').click()

        page.locator(f'[data-action="duplicate-routine"][data-id="{TEMPLATE_ID}"]').click()
        page.wait_for_function('!document.body.inert')
        state = page.evaluate(read_state, DB_NAME)
        original = next(r for r in state['routines'] if r['id'] == TEMPLATE_ID)
        duplicate = next(r for r in state['routines'] if not r['isTemplate'])
        routine_id = duplicate['id']
        assert len(duplicate['days'][0]['exercises']) >= 3

        def open_editor():
            button = page.locator(f'[data-action="routine-edit"][data-id="{routine_id}"]')
            expect(button).to_be_enabled()
            button.click()
            expect(page.locator('#saveRoutine')).to_be_visible()

        def exercise_names():
            return page.locator('#daysEdit .card').first.locator('[data-move-ex]').evaluate_all(
                """buttons => {
                  const rows = [...new Set(buttons.map(b => b.closest('.row.between')))];
                  return rows.map(row => row.querySelector('[data-exercise-name]')?.dataset.exerciseName
                    || row.querySelector('.exercise-open')?.dataset.exerciseName
                    || row.querySelector('b')?.textContent.trim());
                }"""
            )

        open_editor()
        # The routine editor must not compress its exercise description or controls.
        if width <= 600:
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), width
            rows = page.locator('#daysEdit .routine-exercise-row')
            assert rows.count() >= 3
            for index in range(rows.count()):
                row = rows.nth(index)
                geometry = row.evaluate("""el => {
                  const r=el.getBoundingClientRect();
                  const info=el.querySelector('.routine-exercise-info').getBoundingClientRect();
                  const actions=el.querySelector('.routine-exercise-actions').getBoundingClientRect();
                  const reorder=el.querySelector('.routine-exercise-reorder').getBoundingClientRect();
                  return {width:innerWidth, scrollWidth:document.documentElement.scrollWidth,
                    row:{left:r.left,right:r.right},info:{left:info.left,right:info.right},
                    actions:{left:actions.left,right:actions.right},
                    reorder:{left:reorder.left,right:reorder.right},
                    display:getComputedStyle(el).display};
                }""")
                assert geometry['display'] == 'grid', (width, geometry)
                assert geometry['scrollWidth'] <= geometry['width'] + 1, (width, geometry)
                assert geometry['info']['left'] >= geometry['row']['left'] - 1
                assert geometry['info']['right'] <= geometry['row']['right'] + 1
                assert geometry['actions']['left'] >= geometry['row']['left'] - 1
                assert geometry['actions']['right'] <= geometry['row']['right'] + 1
                assert geometry['reorder']['left'] >= geometry['row']['left'] - 1
                assert geometry['reorder']['right'] <= geometry['row']['right'] + 1
            page.locator('#daysEdit [data-day="0"][data-edit-ex="0"]').click()
            modal = page.locator('#routineExerciseModal')
            expect(modal).to_be_visible()
            assert page.evaluate("""() => {
              const overlay=document.querySelector('#routineExerciseModal');
              const dialog=overlay.querySelector('.exercise-modal');
              const r=dialog.getBoundingClientRect();
              const grids=[...dialog.querySelectorAll('.fieldgrid')];
              return r.left>=0 && r.right<=innerWidth+1 &&
                grids.every(g=>{const cells=[...g.children];return cells.length<2||Math.abs(cells[0].getBoundingClientRect().left-cells[1].getBoundingClientRect().left)<1}) &&
                overlay.scrollWidth<=innerWidth+1;
            }"""), width
            expect(modal.locator('#routineExSave')).to_be_visible()
            modal.locator('#routineExCancel').click()
            expect(modal).to_have_count(0)
        initial = [e['name'] for e in duplicate['days'][0]['exercises']]
        up_first = page.locator('#daysEdit [data-day="0"][data-move-ex="0"][data-direction="-1"]')
        down_last = page.locator(f'#daysEdit [data-day="0"][data-move-ex="{len(initial)-1}"][data-direction="1"]')
        expect(up_first).to_be_disabled()
        expect(down_last).to_be_disabled()

        # Move the second exercise up, then move the first exercise down.
        page.locator('#daysEdit [data-day="0"][data-move-ex="1"][data-direction="-1"]').click()
        expect(page.locator('#daysEdit [data-day="0"][data-move-ex="0"][data-direction="1"]')).to_be_enabled()
        page.locator('#daysEdit [data-day="0"][data-move-ex="0"][data-direction="1"]').click()

        # Move the last exercise up and then down; it must return to its original position.
        last = len(initial) - 1
        page.locator(f'#daysEdit [data-day="0"][data-move-ex="{last}"][data-direction="-1"]').click()
        page.locator(f'#daysEdit [data-day="0"][data-move-ex="{last-1}"][data-direction="1"]').click()

        # Persist a non-trivial order and ensure each exercise keeps its own parameters.
        page.locator('#daysEdit [data-day="0"][data-move-ex="2"][data-direction="-1"]').click()
        expected = [initial[0], initial[2], initial[1], *initial[3:]]
        page.locator('#saveRoutine').click()
        expect(page.locator('#saveRoutine')).to_have_count(0)

        saved = page.evaluate(read_state, DB_NAME)
        assert next(r for r in saved['routines'] if r['id'] == TEMPLATE_ID) == original
        changed = next(r for r in saved['routines'] if r['id'] == routine_id)
        assert [e['name'] for e in changed['days'][0]['exercises']] == expected
        before_by_id = {e['id']: e for e in duplicate['days'][0]['exercises']}
        for exercise in changed['days'][0]['exercises']:
            before = before_by_id[exercise['id']]
            for field in ('exerciseId', 'sets', 'reps', 'rest', 'notes', 'variant', 'metric'):
                assert exercise.get(field) == before.get(field), (exercise['name'], field)

        open_editor()
        reopened = [e['name'] for e in duplicate['days'][0]['exercises']]
        actual = page.locator('#daysEdit .card').first.locator('.exercise-open b').all_text_contents()
        assert actual == expected, (actual, expected)
        expect(page.locator('#daysEdit [data-day="0"][data-move-ex="0"][data-direction="-1"]')).to_be_disabled()
        expect(page.locator(f'#daysEdit [data-day="0"][data-move-ex="{len(expected)-1}"][data-direction="1"]')).to_be_disabled()
        assert not errors, errors
        context.close()
    browser.close()

print('Reordenamiento real en GitHub Pages: subir, bajar, límites, guardar y reabrir verificados en móvil y escritorio.')
