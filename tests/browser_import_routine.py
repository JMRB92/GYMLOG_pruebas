"""Only a shared routine may be imported through the direct routine picker."""
import json, os
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
source={'id':'sender-id','isTemplate':True,'name':'Rutina compartida de prueba','days':[
 {'id':'sender-day','name':'Pecho y espalda','exercises':[
  {'id':'sender-a','name':'Jalón individual de prueba','sets':3,'reps':'12, 10, 8','rest':90},
  {'id':'sender-b','name':'Remo individual de prueba','sets':0,'reps':'','rest':120}]}]}
def file(name,payload):
 return {'name':name,'mimeType':'application/json','buffer':json.dumps(payload).encode()}
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 page=browser.new_page(viewport={'width':390,'height':750},service_workers='block')
 msgs=[]
 def dialog(d):msgs.append(d.message);d.dismiss()
 page.on('dialog',dialog);page.goto(BASE)
 nav=page.locator('#nav [data-page="routines"]');nav.wait_for()
 if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
 nav.click(); toolbar=page.locator('.routines-toolbar')
 expect(toolbar.locator('summary')).to_have_count(0)
 button=toolbar.get_by_role('button',name='Importar rutina',exact=True)
 before=page.locator('.gl-routine-card').count()
 with page.expect_file_chooser() as picker:button.click()
 with page.expect_event('dialog') as rejected:
  picker.value.set_files(file('copia.json',{'format':'gymlog-backup','library':[],'routines':[source],'sessions':[]}))
 assert 'Selecciona el archivo de una rutina compartida' in rejected.value.message
 expect(page.locator('.gl-routine-card')).to_have_count(before)
 with page.expect_file_chooser() as picker:button.click()
 picker.value.set_files(file('rutina.gymlog',{'format':'gymlog-routine','version':1,'routine':source}))
 expect(page.locator('.gl-routine-card')).to_have_count(before+1)
 assert msgs[-1]=='Rutina importada.'
 state=page.evaluate('''() => new Promise((resolve,reject)=>{
  const req=indexedDB.open('gymlog-v3-test-db',1);
  req.onerror=()=>reject(req.error);
  req.onsuccess=()=>{
   const db=req.result, tx=db.transaction('records','readonly');
   const record=tx.objectStore('records').get('current');
   record.onsuccess=()=>{db.close();resolve(JSON.parse(record.result.raw))};
   record.onerror=()=>reject(record.error);
  };
 })''')
 imported=next(r for r in state['routines'] if r['name']==source['name'])
 assert not imported['isTemplate'] and imported['id']!=source['id']
 day=imported['days'][0]
 assert day['name']==source['days'][0]['name']
 assert [(e['name'],e['sets'],e['reps']) for e in day['exercises']]==[
  ('Jalón individual de prueba',3,'12, 10, 8'),('Remo individual de prueba',None,'')]
 assert not state['sessions']
 browser.close()
print('Importación directa: selector, rechazo de copias, pauta conservada y regreso a Mis rutinas.')
