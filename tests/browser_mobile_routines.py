"""Reproduce the mobile screenshot with a recovery button and scrolled routine cards."""
import json, os
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
FIXTURE={'version':1,'library':[],'routines':[],'sessions':[],
 'activeSession':{'id':'resume-mobile','status':'active','routineNameSnapshot':'Sesión de móvil',
 'dayNameSnapshot':'Día activo','startedAt':'2026-12-14T11:00:00Z','weightUnit':'kg','exercises':[]},
 'settings':{'unit':'kg','backupReminder':{'mode':'never','until':0}}}
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 for width,scale,scheme in [(320,1,'light'),(360,1.35,'dark'),(390,1,'light'),(412,1,'dark'),(1280,1,'light')]:
  ctx=browser.new_context(viewport={'width':width,'height':750},color_scheme=scheme,service_workers='block',is_mobile=width<600,has_touch=width<600)
  ctx.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(FIXTURE))+");")
  page=ctx.new_page(); page.goto(BASE)
  nav=page.locator('#nav [data-page="routines"]');nav.wait_for()
  if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
  if scale!=1:page.evaluate("s=>{document.documentElement.style.fontSize=16*s+'px'}",scale)
  nav.click()
  share=page.get_by_role('button',name='Compartir GYM LOG',exact=True)
  resume=page.get_by_role('button',name='Recuperar entrenamiento',exact=True)
  expect(share).to_be_visible();expect(resume).to_be_visible()
  assert page.evaluate("""() => {
    const rect = s => document.querySelector(s).getBoundingClientRect();
    const [brand,share,resume] = ['.brandlockup','[data-action="share-link"]','#quickResume'].map(rect);
    const header=rect('.top');
    const overlap=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;
    return document.documentElement.scrollWidth <= innerWidth+1 &&
      [brand,share,resume].every(b=>b.left>=header.left&&b.right<=header.right+1&&b.bottom<=header.bottom+1) &&
      !overlap(brand,share)&&!overlap(brand,resume)&&!overlap(share,resume);
  }""")
  toolbar=page.locator('.routines-toolbar')
  menu=toolbar.locator('summary')
  menu.click()
  expect(toolbar.get_by_role('button',name='Importar desde texto')).to_be_visible()
  expect(toolbar.get_by_role('button',name='Generador local')).to_be_visible()
  menu.click()
  card=page.locator('.gl-routine-card').nth(4)
  card.evaluate("el=>el.scrollIntoView({block:'center'})")
  button=card.get_by_role('button',name='Ver rutina',exact=True)
  if width<600:
   assert toolbar.evaluate("el=>getComputedStyle(el).position")=='static'
   assert page.locator('.version-tag').evaluate("el=>getComputedStyle(el).position")=='static'
   assert button.evaluate("""el=>{
    const r=el.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
    return hit===el||el.contains(hit);
   }""")
  button.click();expect(page.locator('#templateBackdrop')).to_be_visible()
  page.locator('#templateClose').click()
  resume.click();expect(page.locator('.gl-workout-heading')).to_contain_text('Sesión de móvil')
  ctx.close()
 browser.close()
print('Cabecera, scroll, botones y reanudación verificados a 320/360/390/412/1280 px.')
