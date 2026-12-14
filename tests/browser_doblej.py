"""Comparación de las dos plantillas oficiales con las 58 filas de los PDF."""
import json, os
from copy import deepcopy
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
EXPECTED=json.loads('''{"v9qglsh2mw4twqx2":[[["Máquina apertura","12, 10, 8, 6","RIR"],["Máquina press plano","12, 10, 8, 6","RIR"],["Máquina press superior","12, 10, 8, 6","RIR"],["Máquina press inferior","12, 10, 8, 6","RIR"],["Extensión tríceps polea barra Z","12, 10, 8, 6","RIR"],["Máquina fondo tríceps","—","—"]],[["Jalón","12, 10, 8, 6","RIR"],["Máquina remo abierto","12, 10, 8, 6","RIR"],["Máquina espalda alta","12, 10, 8, 6","RIR"],["Remo en máquina asistida","12, 10, 8, 6","RIR"],["Curl bíceps máquina/polea unilateral","12, 10, 8, 6","RIR"],["Curl bíceps máquina discos","12, 10, 8, 6","RIR"]],[["Máquina aductores","12, 10, 8, 6","RIR"],["Máquina femoral sentado","12, 10, 8, 6","RIR"],["Máquina extensión cuádriceps","12, 10, 8, 6","RIR"],["Zancadas","20 pasos","—"],["Hip Thrust","10 × 3","RIR"],["Prensa pendular","12, 10, 8, 6","RIR"]],[["Máquina vuelo pájaro","12, 10, 8, 6","RIR"],["Press militar agarre frontal","12, 10, 8, 6","RIR"],["Hombro frontal polea barra recta","12, 10, 8, 6","RIR"],["Máquina asistida hombro trasero","12, 10, 8, 8","RIR"],["Vuelo pájaro mancuerna","12, 10, 8, 6","RIR"]],[["Jalón agarre estrecho","12, 10, 8, 6","RIR"],["Máquina «T» agarre superior","12, 10, 8, 6","RIR"],["Press plano","12, 10, 8, 6","RIR"],["Press superior","12, 10, 8, 6","RIR"],["Tríceps polea barra Z","12, 10, 8, 6","RIR"],["Bíceps barra Z","12, 10, 8, 6","RIR"]]],"2naoxvgdmw4twqx1":[[["Máquina de aductores glúteos","3 series × 12, 10, 8","—"],["Hip thrust","3 series × 12, 10, 8","—"],["Máquina patada de glúteo tumbada","3 series × 12, 10, 8","—"],["Búlgaras","3 series × 12, 10, 8","—"],["Máquina femoral sentado","3 series × 12, 10, 8","—"],["Peso muerto rumano","3 series × 12, 10, 8","—"]],[["Jalón","3 series × 12, 10, 8","—"],["Remo abierto en polea","3 series × 12, 10, 8","—"],["Máquina asistida espalda alta","3 series × 12, 10, 8","—"],["Máquina hombro trasero","3 series × 12, 10, 8","—"],["Curl de bíceps con barra Z","3 series × 12, 10, 8","—"],["Curl martillo","3 series × 12, 10, 8","—"]],[["Máquina aductor","3 series × 12, 10, 8","—"],["Máquina extensión de cuádriceps","3 series × 12, 10, 8","—"],["Zancadas (20 pasos)","3 series × 12, 10, 8","—"],["Hack","3 series × 12, 10, 8","—"],["Prensa pendular","3 series × 12, 10, 8","—"]],[["Máquina elevaciones laterales","3 series × 12, 10, 8","—"],["Press militar","3 series × 12, 10, 8","—"],["Hombro frontal en polea con barra recta","3 series × 12, 10, 8","—"],["Máquina apertura de pecho","3 series × 12, 10, 8","—"],["Extensión de tríceps en polea con barra Z","3 series × 12, 10, 8","—"],["Máquina fondos de tríceps","3 series × 12, 10, 8","—"],["Curl de bíceps en polea con barra Z","—","—"]],[["Máquina aductores","3 series × 12, 10, 8","—"],["Máquina femoral sentado","3 series × 12, 10, 8","—"],["Máquina patada de glúteo tumbada","3 series × 12, 10, 8","—"],["Máquina extensión de cuádriceps","3 series × 12, 10, 8","—"],["Ejercicio de silla para cuádriceps","3 series × 1 minuto","—"]]]}''')
TITLES={
 'v9qglsh2mw4twqx2':['Pecho y tríceps','Espalda y bíceps','Piernas completas','Hombros','Tren superior: espalda, pecho y brazos'],
 '2naoxvgdmw4twqx1':['Glúteo y femoral','Espalda, hombro trasero y bíceps','Cuádriceps y aductores','Hombros, bíceps, tríceps y pecho','Piernas completas']
}
definitions=json.loads(Path('data/routines.json').read_text())
targets=[r for r in definitions if r['id'] in EXPECTED]
old=deepcopy(targets)
for r in old:
 r['active']=True
 r['sourceNotes']='Versión anterior'
 r['days'][0]['exercises'][0]['name']='Movimiento equivocado'
 r['days'][4]['exercises'].pop()
personal={'id':'personal','isTemplate':False,'name':'Tabla entrenamiento Doble J Gym 2','active':False,'days':[{'id':'pday','name':'Personal','exercises':[]}]}
history={'id':'hist','status':'completed','completedAt':'2026-10-15T17:30:00.000Z','routineId':old[0]['id'],'routineNameSnapshot':'Historial Doble J','dayId':old[0]['days'][0]['id'],'dayNameSnapshot':'Original histórico','exercises':[]}
state={'version':1,'library':[],'routines':old+[personal],'sessions':[history],'activeSession':None,'settings':{'unit':'kg','backupReminder':{'mode':'never','until':0}}}
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
 ctx.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(state))+");")
 page=ctx.new_page()
 page.goto(os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/'))
 nav=page.locator('#nav [data-page="routines"]')
 nav.wait_for()
 if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
 for r in targets:
  rid=r['id']
  nav.click()
  page.locator(f'[data-action="view-template"][data-id="{rid}"]').click()
  modal=page.locator('#templateBackdrop')
  assert modal.locator('.readonly-day h4').all_text_contents()==[f'Día {i+1} — {t}' for i,t in enumerate(TITLES[rid])]
  for d,rows in zip(modal.locator('.readonly-day').all(),EXPECTED[rid],strict=True):
   for actual,(name,prescription,rir) in zip(d.locator('div.small').all(),rows,strict=True):
    assert actual.locator('button').inner_text().removesuffix(' ⓘ')==name
    body=actual.inner_text().split('ⓘ',1)[1]
    first=body.strip().removeprefix('— ').split(' · ')[0]
    assert first==prescription,(name,first,prescription)
    assert (' · RIR indicado sin valor' in body)==(rir=='RIR'),(name,body)
  if rid=='2naoxvgdmw4twqx1':expect(modal).to_contain_text('aumentar el tiempo progresivamente')
  expect(modal).not_to_contain_text('Versión anterior')
  page.locator('#templateClose').click()
  saved=page.evaluate("JSON.parse(localStorage.getItem('gymlog_pruebas_db'))")
  assert next(x for x in saved['routines'] if x['id']==rid)['active']
  assert next(x for x in saved['routines'] if x['id']=='personal')==personal
  assert saved['sessions']==[history]
 # Sin inventar series cuando falta la pauta, incluso al empezar el día.
 r=next(r for r in targets if r['id']=='2naoxvgdmw4twqx1'); d=r['days'][3]
 nav.click()
 start=page.locator(f'[data-action="choose-start"][data-id="{r["id"]}"]')
 start.evaluate("el=>{for(let p=el.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true}")
 start.click()
 page.locator(f'[data-action="start-day"][data-day="{d["id"]}"]').click()
 if page.locator('#adClose').count():page.locator('#adClose').click()
 row=page.locator(f'[data-session-exercise="{d["exercises"][-1]["id"]}"]')
 expect(row).to_contain_text('Curl de bíceps en polea con barra Z')
 expect(row.locator('.setrow')).to_have_count(0)
 browser.close()
print('Doble J: 58 filas, días, pautas, migración y conservación en Chromium.')

