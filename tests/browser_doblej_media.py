"""Media for Doble J template positions and their exercise cards, without reassignment."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
DEFS=json.loads(Path('data/routines.json').read_text())
TARGETS={r['id']:r for r in DEFS if r['id'] in {'v9qglsh2mw4twqx2','2naoxvgdmw4twqx1'}}
MISSING={'ostgs2unmw4twqx1','3o0eivffmw4twqx1','9io3hgicmw4twqx4','ketcphvpmw4twqx5'}

with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 page=browser.new_page(viewport={'width':390,'height':844},service_workers='block')
 # The network availability of existing remote references is a separate matter.
 page.route('https://tamadu.app/**',lambda route:route.fulfill(status=200,content_type='image/webp',path='assets/exercises/curl-barra-z.webp'))
 page.goto(BASE)
 nav=page.locator('#nav [data-page="routines"]')
 nav.wait_for()
 if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
 visualized, supplements, ai_assets = 0, 0, set()
 for rid,routine in TARGETS.items():
  nav.click()
  page.locator(f'[data-action="view-template"][data-id="{rid}"]').click()
  for ex in [ex for d in routine['days'] for ex in d['exercises']]:
   page.locator(f'#templateBackdrop button[data-exercise-id="{ex["id"]}"]').click()
   dialog=page.locator('#exerciseDetailBackdrop')
   expect(dialog.locator('#exDetailTitle')).to_have_text(ex['name'])
   image=dialog.locator('#exerciseDetailImage')
   if ex['id'] not in MISSING:
    expect(image).to_have_count(1)
    src=image.get_attribute('src')
    assert 'sin-imagen' not in src,ex['name']
    visualized+=1
    if dialog.get_by_text('Ilustración de:',exact=True).count():supplements+=1
    if src.startswith('assets/doblej-routine-media/'):
     for img in dialog.locator('img[src^="assets/doblej-routine-media/"]').all():
      assert img.evaluate("async im=>{await im.decode();return [im.naturalWidth,im.naturalHeight]}")==[820,820]
      ai_assets.add(img.get_attribute('src'))
   else:
    expect(image).to_have_count(0)
    expect(dialog.locator('img[data-illustration-phase]')).to_have_count(0)
   page.locator('#exerciseDetailClose').click()
  page.locator('#templateClose').click()
 assert visualized==54 and supplements==25 and len(ai_assets)==18, (visualized,supplements,len(ai_assets))
 rid='2naoxvgdmw4twqx1'
 start=page.locator(f'[data-action="choose-start"][data-id="{rid}"]')
 start.evaluate("el=>{for(let p=el.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true}")
 start.click()
 day=TARGETS[rid]['days'][0]
 page.locator(f'[data-action="start-day"][data-day="{day["id"]}"]').click()
 if page.locator('#adClose').count():page.locator('#adClose').click()
 for exid,src in (('gwe39zmmmw4twqx1','assets/doblej-routine-media/patada-gluteo-tumbada-inicio.webp'),('m0ue8kuzmw4twqx1','https://tamadu.app/exercise/294/294_side_start.webp')):
  image=page.locator(f'[data-session-exercise="{exid}"] img.exercise-inline-image')
  expect(image).to_have_attribute('src',src)
  assert image.evaluate("async im=>{await im.decode();return im.naturalWidth>0}")
 expect(page.locator('[data-session-exercise="ostgs2unmw4twqx1"] img.exercise-inline-image')).to_have_count(0)
 browser.close()
print('Doble J: 25 huecos cubiertos, 29 imágenes previas intactas y 4 referencias ambiguas sin sustituir.')
