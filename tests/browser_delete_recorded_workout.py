"""Delete from the saved workout editor and detail without altering the routine."""
import json, os
from playwright.sync_api import expect, sync_playwright

BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
routine=dict(id='routine-test-trash',name='Rutina de la prueba',days=[dict(id='day1',name='Día 1',exercises=[])])
sessions=[dict(id=i,routineId=routine['id'],status='completed',completedAt=date,
               routineNameSnapshot=routine['name'],dayNameSnapshot='Día 1',exercises=[])
          for i,date in [('record-to-delete','2026-10-12T12:00:00Z'),('other-record','2026-10-11T12:00:00Z')]]
initial=dict(version=1,library=[],routines=[routine],sessions=sessions,settings={'unit':'kg'})
read="""() => new Promise((ok,no)=>{
 const req=indexedDB.open('gymlog-v3-test-db',1);
 req.onerror=()=>no(req.error);
 req.onsuccess=()=>{const d=req.result,tx=d.transaction('records','readonly'),r=tx.objectStore('records').get('current');
 r.onsuccess=()=>{d.close();ok(JSON.parse(r.result.raw))};r.onerror=()=>no(r.error);}
})"""
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 for width in (320,390,1280):
  c=b.new_context(viewport={'width':width,'height':750},is_mobile=width<600,has_touch=width<600,service_workers='block')
  c.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(initial))+");")
  page=c.new_page();page.goto(BASE)
  page.locator('#nav [data-page="home"]').wait_for()
  if page.locator('#privacyHide').count():page.locator('#privacyHide').click()
  history=page.get_by_role('button',name='Historial',exact=True)
  history.click()
  row=page.locator('[data-action="view-session"][data-id="record-to-delete"]')
  row.click()
  detail=page.get_by_role('button',name='Eliminar entrenamiento',exact=True)
  expect(detail).to_be_visible()
  page.get_by_role('button',name='Editar datos del entrenamiento',exact=True).click()
  modal=page.get_by_role('dialog',name='Editar datos del entrenamiento')
  delete=modal.get_by_role('button',name='Eliminar entrenamiento',exact=True)
  expect(delete).to_be_visible()
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
  modal.get_by_label('Nombre',exact=True).fill('Cambio que no se guardará')
  confirmations=[]
  def reject(dialog):
   confirmations.append(dialog.message);dialog.dismiss()
  page.once('dialog',reject); delete.click()
  assert 'papelera' in confirmations[-1] and 'rutina no se borrará' in confirmations[-1]
  expect(modal).to_be_visible()
  assert len(page.evaluate(read)['sessions'])==2
  page.once('dialog',lambda dialog:dialog.accept());delete.click()
  expect(modal).to_have_count(0)
  expect(row).to_have_count(0)
  expect(page.locator('[data-action="view-session"][data-id="other-record"]')).to_be_visible()
  state=page.evaluate(read)
  assert len(state['sessions'])==1 and state['sessions'][0]['id']=='other-record'
  entry=next(x for x in state['trash'] if x['item']['id']=='record-to-delete')
  assert entry['item']['routineNameSnapshot']==routine['name']
  assert next(x for x in state['routines'] if x['id']==routine['id'])['name']==routine['name']
  page.reload()
  page.locator('#nav [data-page="more"]').click();page.locator('#main [data-go="exchange"]').click()
  restore=page.locator('[data-action="trash-restore"][data-kind="session"][data-id="record-to-delete"]')
  restore.evaluate("el=>{for(let p=el.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true}")
  restore.click();expect(restore).to_have_count(0)
  assert {x['id'] for x in page.evaluate(read)['sessions']}=={'record-to-delete','other-record'}
  page.locator('#nav [data-page="home"]').click();history.click();row.click()
  page.once('dialog',lambda dialog:dialog.accept());detail.click();expect(row).to_have_count(0)
  assert page.evaluate(read)['sessions'][0]['id']=='other-record'
  c.close()
 b.close()
print('Eliminar desde detalle y editor, cancelar y restaurar: 320, 390 y 1280 px.')
