"""Audit workout thumbnails in copies of the PRO and Doble J templates."""
from datetime import datetime, timezone
from pathlib import Path
import json, os
from playwright.sync_api import expect, sync_playwright

base=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
key=os.environ.get('GYMLOG_LEGACY_KEY','gymlog_pruebas_db')
target={'saaf23izmw4twqx1','v9qglsh2mw4twqx2','2naoxvgdmw4twqx1'}
templates=[r for r in json.loads(Path('data/routines.json').read_text()) if r['id'] in target]
assert len(templates)==3
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 missing=[];total=0
 for routine in templates:
  for i,day in enumerate(routine['days']):
   es=[{**e,'id':f'copied-slot-{j}','sets':[]} for j,e in enumerate(day['exercises'])]
   total+=len(es)
   state={'version':1,'library':[],'routines':[],'sessions':[],'settings':{'unit':'kg'},'activeSession':{
      'id':'active-copy','status':'active','routineNameSnapshot':routine['name']+' (copia)','dayNameSnapshot':day['name'],
      'startedAt':datetime.now(timezone.utc).isoformat(),'weightUnit':'kg','exercises':es}}
   c=b.new_context(viewport={'width':390,'height':750},is_mobile=True,has_touch=True,service_workers='block')
   c.add_init_script(f"if(localStorage.getItem({json.dumps(key)})===null)localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(state))});")
   p=c.new_page();p.goto(base);p.locator('#nav [data-page="home"]').wait_for()
   if p.locator('#privacyHide').count():p.locator('#privacyHide').click()
   p.locator('#quickResume').click()
   for e in es:
    header=p.locator(f'[data-session-exercise="{e["id"]}"] .gl-sticky-exercise')
    img=header.locator('img')
    if not img.count():missing.append((routine['name'],day['name'],e['name'],e.get('exerciseId'),e.get('referenceExerciseId')))
    if e['name']=='Remo con apoyo de pecho':
     assert img.count()
     assert img.get_attribute('src')=='assets/technogym-illustrations/technogym-chest-supported-row-inicio.webp'
     img.scroll_into_view_if_needed()
     assert img.evaluate("async im=>{await im.decode();return im.naturalWidth===820}")
     historic={**e,'referenceExerciseId':'1330'}
     result=p.evaluate("""ex=>{const ref={id:'technogym-chest-supported-row',isExcel:true};
         return window.GymProRoutineMedia.find(ex,[ref],{visual:()=>({image:'test-image'})})?.ref?.id}""",historic)
     assert result=='technogym-chest-supported-row'
   c.close()
 b.close()
assert not missing,missing
assert total==94,total
print(f'{total} miniaturas verificadas en copias de PRO y Doble J.')
