"""Rest timer only in the workout; pinned card retains the clickable thumbnail."""
from datetime import datetime, timezone
import json,os
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
EX_ID='sticky-ex'
SRC='assets/technogym-illustrations/technogym-seated-adductor-inicio.webp'
state={'version':1,'library':[],'routines':[],'sessions':[
 {'id':'old-no-unit','status':'completed','completedAt':'2026-10-15T17:30:00Z',
  'exercises':[{'id':'old-series','exerciseId':'technogym-seated-adductor','name':'Aductor en máquina','metric':'reps',
  'sets':[{'weight':50,'reps':5,'completed':True},{'weight':42.5,'reps':10,'completed':True}]}]}],
 'activeSession':{'id':'sticky-workout','status':'active','routineNameSnapshot':'Entreno de prueba',
 'dayNameSnapshot':'Pierna','startedAt':datetime.now(timezone.utc).isoformat(),'weightUnit':'kg',
 'exercises':[{'id':EX_ID,'exerciseId':'technogym-seated-adductor','name':'Aductor en máquina','metric':'reps','rest':90,
 'sets':[{'id':f's{i}','weight':40,'reps':10,'completed':False} for i in range(10)]}]},
 'restTimer':{'running':True,'end':int(datetime.now(timezone.utc).timestamp()*1000)+600000,'remaining':600,'open':True,'hidden':False},
 'settings':{'unit':'kg','backupReminder':{'mode':'never','until':0}}}
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 for width in (320,390,1280):
  ctx=browser.new_context(viewport={'width':width,'height':750},service_workers='block',is_mobile=width<600,has_touch=width<600)
  ctx.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(state))+");")
  page=ctx.new_page();page.goto(BASE)
  nav=page.locator('#nav')
  nav.locator('[data-page="home"]').wait_for()
  if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
  floating=page.locator('#floatingTimer')
  for dest in ('home','routines','library','progress','water','more'):
   nav.locator(f'[data-page="{dest}"]').click()
   expect(floating).to_be_hidden()
   assert not page.locator('body').evaluate("el=>el.classList.contains('gl-timer-visible')")
  page.locator('#main [data-go="timer"]').click()
  expect(floating).to_be_hidden()
  expect(page.locator('[data-action="timer-toggle"]')).to_have_text('Pausar')
  page.locator('#quickResume').click()
  expect(floating).to_be_visible()
  card=page.locator(f'[data-session-exercise="{EX_ID}"]')
  expect(card.locator('.gl-previous-set').nth(0)).to_contain_text('50 kg × 5')
  expect(card.locator('.gl-previous-set').nth(1)).to_contain_text('42.5 kg × 10')
  header=card.locator('.gl-sticky-exercise')
  expect(header.get_by_text('Aductor en máquina',exact=False)).to_be_visible()
  thumb=header.get_by_role('button',name='Ver imagen de Aductor en máquina')
  image=thumb.locator('img')
  expect(image).to_have_attribute('src',SRC)
  assert image.evaluate("async im=>{await im.decode();return im.naturalWidth===820}")
  expect(card.locator('img.exercise-inline-image')).to_have_count(1)
  card.evaluate("el=>window.scrollTo({top:window.scrollY+el.getBoundingClientRect().top+130,behavior:'instant'})")
  assert page.evaluate("""() => {
   const sticky=document.querySelector('.gl-sticky-exercise').getBoundingClientRect();
   const top=document.querySelector('.top').getBoundingClientRect();
   const image=document.querySelector('.gl-sticky-exercise img').getBoundingClientRect();
   const hit=document.elementFromPoint(image.left+image.width/2,image.top+image.height/2);
   return Math.abs(sticky.top-top.bottom)<=2 && image.top>=sticky.top && image.bottom<=sticky.bottom && hit?.matches('.gl-sticky-exercise img');
  }""")
  thumb.click();expect(page.locator('#exDetailTitle')).to_have_text('Aductor en máquina')
  page.locator('#exerciseDetailClose').click()
  floating.locator('#floatingTimerAdd').click()
  expect(floating.locator('#floatingTimerToggle')).to_have_text('Pausar')
  floating.locator('#floatingTimerToggle').click()
  expect(floating.locator('#floatingTimerToggle')).to_have_text('Iniciar')
  nav.locator('[data-page="home"]').click();expect(floating).to_be_hidden()
  page.locator('#quickResume').click();expect(floating).to_be_visible()
  expect(floating.locator('#floatingTimerToggle')).to_have_text('Iniciar')
  floating.locator('#floatingTimerClose').click();expect(floating).to_be_hidden()
  ctx.close()
 browser.close()
print('Reloj solo en entrenamiento y miniatura clicable al deslizar: 320, 390 y 1280 px.')
