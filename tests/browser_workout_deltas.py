"""Show signed, independent weight and repetition changes with accessible visual cues."""
import json, os
from playwright.sync_api import expect, sync_playwright

base=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
key=os.environ.get('GYMLOG_LEGACY_KEY','gymlog_pruebas_db')
ex='comparison-test'
def sets(rows):
 return [{'id':f's{i}','weight':w,'reps':r,'completed':done} for i,(w,r,done) in enumerate(rows)]
exercise={'id':ex,'exerciseId':'technogym-seated-adductor','name':'Aductor en máquina','metric':'reps','rest':90}
previous=sets([(20,15,True),(30,12,True),(30,12,True),(30,12,True)])
current=sets([(25,13,True),(27.5,14,True),(30,12,True),(29,10,False)])
base_db={'version':1,'library':[],'routines':[],'sessions':[{'id':'prior','status':'completed','weightUnit':'kg',
 'completedAt':'2026-10-15T17:30:00Z','exercises':[{**exercise,'sets':previous}]}],
 'activeSession':{'id':'current','status':'active','routineNameSnapshot':'Entreno de comparación','dayNameSnapshot':'Pierna',
 'startedAt':'2026-12-14T16:30:00Z','weightUnit':'kg','exercises':[{**exercise,'sets':current}]}}
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 for width,theme,up,down in [(390,'dark','rgb(129, 219, 166)','rgb(255, 157, 167)'),(1280,'light','rgb(22, 108, 67)','rgb(169, 31, 50)')]:
  c=b.new_context(viewport={'width':width,'height':750},is_mobile=width<600,has_touch=width<600,service_workers='block')
  db={**base_db,'settings':{'unit':'kg','theme':theme}}
  c.add_init_script(f"if(localStorage.getItem({json.dumps(key)})===null)localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(db))});")
  page=c.new_page();page.goto(base)
  resume=page.locator('#quickResume');expect(resume).to_be_visible()
  if page.locator('#privacyHide').count():page.locator('#privacyHide').click()
  resume.click()
  row=page.locator(f'[data-session-exercise="{ex}"] .setrow')
  for i,inc,dec in [(0,'+5 kg','−2 reps'),(1,'+2 reps','−2.5 kg')]:
   pos=row.nth(i).locator('.gl-set-delta.is-up');neg=row.nth(i).locator('.gl-set-delta.is-down')
   expect(pos).to_have_text(inc);expect(neg).to_have_text(dec)
   assert pos.evaluate('x=>getComputedStyle(x).color')==up
   assert neg.evaluate('x=>getComputedStyle(x).color')==down
  expect(row.nth(2).locator('.gl-set-delta')).to_have_count(0)
  expect(row.nth(3).locator('.gl-set-delta')).to_have_count(0)
  c.close()
 b.close()
print('Subidas y bajadas visibles a la vez, en móvil oscuro y escritorio claro.')
