"""Changing a lower exercise in the routine editor opens a visible picker."""
import json, os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

base=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
key=os.environ.get('GYMLOG_LEGACY_KEY','gymlog_pruebas_db')
db_name=os.environ.get('GYMLOG_DB_NAME','gymlog-v3-test-db')
template_id='v9qglsh2mw4twqx2'
template=next(r for r in json.loads(Path('data/routines.json').read_text()) if r['id']==template_id)
fixture=dict(version=1,library=[],routines=[],sessions=[],settings={'unit':'kg','backupReminder':{'mode':'never','until':0}})
read="""name=>new Promise((ok,no)=>{
 const req=indexedDB.open(name,1);req.onerror=()=>no(req.error);
 req.onsuccess=()=>{const d=req.result,tx=d.transaction('records','readonly'),r=tx.objectStore('records').get('current');
 r.onsuccess=()=>{d.close();ok(JSON.parse(r.result.raw))};r.onerror=()=>no(r.error);}
})"""
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 for width in (320,390,1280):
  c=b.new_context(viewport={'width':width,'height':750},is_mobile=width<600,has_touch=width<600,service_workers='block')
  c.add_init_script(f"if(localStorage.getItem({json.dumps(key)})===null)localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(fixture))});")
  page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(base)
  nav=page.locator('#nav [data-page="routines"]');nav.wait_for()
  if page.locator('#privacyHide').count():page.locator('#privacyHide').click()
  nav.click()
  page.locator(f'[data-action="duplicate-routine"][data-id="{template_id}"]').click()
  page.wait_for_function('!document.body.inert')
  st=page.evaluate(read,db_name)
  original=next(r for r in st['routines'] if r['id']==template_id)
  duplicate=next(r for r in st['routines'] if not r['isTemplate'])
  rid=duplicate['id']
  def edit():
   btn=page.locator(f'[data-action="routine-edit"][data-id="{rid}"]')
   expect(btn).to_be_enabled();btn.click()
   expect(page.locator('#rName')).to_be_visible()
  edit()
  page.locator('#rName').fill('Copia de pruebas con cambios sin guardar')
  change=page.locator('[data-replace-ex="2"][data-day="4"]')
  change.scroll_into_view_if_needed()
  assert page.evaluate('scrollY')>250
  change.tap() if width<600 else change.click()
  dlg=page.get_by_role('dialog',name='Cambiar ejercicio')
  expect(dlg).to_be_visible(timeout=5000)
  searchable=dlg.get_by_role('textbox',name='Buscar ejercicio')
  expect(searchable).to_be_in_viewport()
  expect(dlg.get_by_role('button',name='Cancelar')).to_be_in_viewport()
  dlg.get_by_role('button',name='Cancelar').click();expect(dlg).to_have_count(0)
  expect(change).to_be_focused()
  expect(page.locator('#rName')).to_have_value('Copia de pruebas con cambios sin guardar')
  change.click();searchable.fill('Press de banca')
  matches=dlg.locator('[data-pick]')
  expect(matches.first).to_be_visible()
  chosen=matches.first.get_attribute('data-pick')
  name=matches.first.inner_text().split('·')[0].strip()
  matches.first.click()
  expect(dlg).to_have_count(0)
  expect(change).to_be_focused()
  expect(page.locator('#rName')).to_have_value('Copia de pruebas con cambios sin guardar')
  page.locator('#saveRoutine').click()
  expect(page.locator('#rName')).to_have_count(0)
  saved=page.evaluate(read,db_name)
  assert next(r for r in saved['routines'] if r['id']==template_id)==original
  changed=next(r for r in saved['routines'] if r['id']==rid)
  assert changed['name']=='Copia de pruebas con cambios sin guardar'
  for di,(day_before,day_after) in enumerate(zip(duplicate['days'],changed['days'],strict=True)):
   for ei,(x,y) in enumerate(zip(day_before['exercises'],day_after['exercises'],strict=True)):
    if (di,ei)==(4,2):
     assert y['exerciseId']==chosen and y['name']==name
     assert all(x.get(f)==y.get(f) for f in ('id','sets','reps','rest','notes'))
    else: assert x==y
  edit()
  change.click();expect(dlg).to_be_visible()
  page.keyboard.press('Escape');expect(dlg).to_have_count(0)
  assert not errors,errors
  c.close()
 b.close()
print('Cambiar ejercicio desde una copia y tras volver a editar: 320, 390 y 1280 px.')
