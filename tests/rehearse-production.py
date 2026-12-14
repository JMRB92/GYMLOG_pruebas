"""Rehearse real public 2.x → 3.x on the same origin and app URL, with invented data."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
import os
import importlib.util
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('release_build',ROOT/'scripts/build-production.py')
release_build=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_build)
STORE='gymlog-v2-production'
TEST_STORE='gymlog-v3-test-db'
CACHE='gymlog-production-v3.0-release-1'
FIXTURE={
 'version':1,
 'library':[{'id':'qa-ex','name':'Remo de revisión','group':'Espalda','isCustom':True}],
 'routines':[{'id':'qa-r','name':'Rutina personal de revisión','isTemplate':False,'active':True,'days':[
  {'id':'qa-d','name':'Día de revisión','exercises':[{'id':'qa-slot','exerciseId':'qa-ex','name':'Remo de revisión','sets':2,'reps':'10','rest':90}]}]}],
 'sessions':[{'id':'qa-s','status':'completed','completedAt':'2026-10-15T17:30:00Z','routineNameSnapshot':'Historial de revisión',
  'dayNameSnapshot':'Día de revisión','weightUnit':'kg','exercises':[{'id':'qa-old','exerciseId':'qa-ex','name':'Remo de revisión','sets':[{'weight':61,'reps':11,'completed':True}]}]}],
 'activeSession':{'id':'qa-active','routineId':'qa-r','routineNameSnapshot':'Sesión pendiente de revisión','dayId':'qa-d',
  'dayNameSnapshot':'Día de revisión','status':'active','startedAt':'2026-12-14T10:00:00Z','weightUnit':'kg',
  'exercises':[{'id':'qa-as','exerciseId':'qa-ex','name':'Remo de revisión','metric':'reps','rest':90,'sets':[{'id':'qa-set','weight':62,'reps':8,'completed':True}]}]},
 'trash':[{'kind':'routine','item':{'id':'qa-deleted','name':'Personal en papelera','isTemplate':False,'days':[]},'deletedAt':'2026-11-02T12:00:00Z'}],
 'measurements':[{'id':'qa-m','date':'2026-11-03','values':{'weight':82}}],
 'photos':[],
 'settings':{'unit':'kg','theme':'dark','autoTimer':False,'compound':150,'isolation':90,'timerDefaultsV110':True,'backupReminder':{'mode':'never','until':0}},
 'lastRoutine':'qa-r','lastDay':'qa-d'
}
PHONY_TEST={'version':1,'library':[],'sessions':[],'routines':[{'id':'only-test','name':'Solo pruebas','isTemplate':False,'days':[]}]}


def signature(s):
 h=2166136261
 for c in s:
  h=((h^ord(c))*16777619)&0xffffffff
 return format(h,'x')


def seed(ctx, data=None, flags=False, legacy='localStorage', sig=''):
 prefix=json.dumps({'gymlog_db':json.dumps(data)} if data is not None else {})
 ctx.add_init_script(f"""if(!sessionStorage.getItem('gymlog-rehearsal-seeded')){{
  for(const [k,v] of Object.entries({prefix})) {legacy}.setItem(k,v);
  localStorage.setItem('gymlog_pruebas_db',{json.dumps(json.dumps(PHONY_TEST))});
  sessionStorage.setItem('gymlog-rehearsal-seeded','1');
  if({str(flags).lower()}) {{
   localStorage.setItem('gymlog_pro_active','1');localStorage.setItem('gymlog_pro_signature',{json.dumps(sig)});
   localStorage.setItem('gymlog_privacy_hide','1');
   localStorage.setItem('gymlog_test_pro_active','0');
  }}
 }}""")


def record(page, key='current', db=STORE):
 return page.evaluate("""({db,key})=>new Promise((resolve,reject)=>{
  const req=indexedDB.open(db,1);
  req.onupgradeneeded=()=>{req.transaction.abort();reject(Error('base no creada'))};
  req.onerror=()=>reject(req.error);
  req.onsuccess=()=>{
   const conn=req.result,tx=conn.transaction('records','readonly'),q=tx.objectStore('records').get(key);
   tx.oncomplete=()=>{conn.close();resolve(q.result??null)};tx.onabort=()=>reject(tx.error);
  };
 })""",{'db':db,'key':key})


def view_ready(page):
 page.locator('#nav [data-page="routines"]').wait_for()
 if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()


def fields(page):
 data=json.loads(record(page)['raw'])
 assert [r['id'] for r in data['routines'] if not r['isTemplate']]==['qa-r']
 assert [s['id'] for s in data['sessions']]==['qa-s']
 assert data['sessions'][0]['exercises'][0]['sets'][0]['weight']==61
 assert data['activeSession']['id']=='qa-active'
 assert data['activeSession']['exercises'][0]['sets'][0]['weight']==62
 assert data['activeSession']['exercises'][0]['sets'][0]['completed'] is True
 assert data['trash'][0]['item']['id']=='qa-deleted' and data['measurements']==FIXTURE['measurements']
 assert {k:data['settings'][k] for k in FIXTURE['settings']}==FIXTURE['settings']
 assert (data['lastRoutine'],data['lastDay'])==('qa-r','qa-d')
 return data


def run(public, chrome):
 with tempfile.TemporaryDirectory() as tmp:
  candidate=release_build.build(Path(tmp)/'GYMLOG')
  class App(SimpleHTTPRequestHandler):
   generation='old'
   def translate_path(self, path):
    parts=urlsplit(path).path.split('/')
    bases={'GYMLOG':public if App.generation=='old' else candidate,
           'GYMLOG_pruebas':ROOT, 'ambito-incorrecto':candidate}
    selected=bases.get(parts[1],candidate)
    return super().translate_path('/'.join(parts[2:])).replace(self.directory,str(selected),1)
   def end_headers(self):
    self.send_header('Cache-Control','no-store')
    super().end_headers()
   def log_message(self,*args):pass
  server=ThreadingHTTPServer(('127.0.0.1',0),partial(App,directory=tmp))
  Thread(target=server.serve_forever,daemon=True).start()
  base=f'http://127.0.0.1:{server.server_port}'
  prod=base+'/GYMLOG/'
  sig=signature(json.loads((public/'config/pro-config.json').read_text())['password'])
  with sync_playwright() as pw:
   browser=pw.chromium.launch(headless=True,executable_path=chrome)
   # Existing public profile: genuine 2.x app opens and writes the record before the upgrade.
   ctx=browser.new_context(viewport={'width':390,'height':844},accept_downloads=True)
   seed(ctx,FIXTURE,True,sig=sig)
   p=ctx.new_page();p.goto(prod);view_ready(p);fields(p)
   old=record(p)
   p.evaluate('navigator.serviceWorker.ready')
   p.wait_for_function('!!navigator.serviceWorker.controller')
   App.generation='new'
   p.evaluate('async()=>{const reg=await navigator.serviceWorker.getRegistration();await reg.update()}')
   p.wait_for_function('async name=>(await caches.keys()).includes(name)',arg=CACHE)
   p.reload();view_ready(p)
   assert p.title()=='GYM LOG 3.0'
   fields(p)
   assert record(p,'before-release-v3')==old
   assert p.evaluate("localStorage.getItem('gymlog_pro_active')")=='1'
   assert p.evaluate("localStorage.getItem('gymlog_pro_signature')")==sig
   assert p.evaluate("localStorage.getItem('gymlog_privacy_hide')")=='1'
   expect(p.locator('#privacyAccept')).to_have_count(0)
   assert p.evaluate("localStorage.getItem('gymlog_test_pro_active')")=='0'
   p.locator('#nav [data-page="routines"]').click()
   expect(p.get_by_text('PRO - Hipertrofia 5 días',exact=True)).to_be_visible()
   calf=p.locator('.gl-routine-card').filter(has_text='Calistenia 3 días')
   expect(calf).not_to_contain_text('Synergym')
   expect(p.locator('.gl-routine-card').filter(has_text='Fuerza inicial 3 días')).to_contain_text('Synergym')
   p.locator('#nav [data-page="more"]').click();p.locator('[data-go="exchange"]').click()
   with p.expect_download() as downloaded:p.locator('[data-action="backup-pre-release"]').click()
   assert json.loads(Path(downloaded.value.path()).read_text())['sessions'][0]['id']=='qa-s'
   for _ in range(2):
    p.reload();view_ready(p);fields(p)
    assert record(p,'before-release-v3')==old
   manifest=p.request.get(prod+'manifest.webmanifest').json()
   old_identity=json.loads((public/'manifest.webmanifest').read_text())
   assert all(manifest[k]==old_identity.get(k,old_identity['start_url']) for k in ('id','start_url','scope'))
   p.evaluate('navigator.serviceWorker.ready')
   ctx.set_offline(True)
   p.reload();view_ready(p);fields(p)
   assert p.title()=='GYM LOG 3.0'
   expect(p.locator('#quickResume')).to_be_visible()
   ctx.set_offline(False)
   test=p.context.new_page();test.goto(base+'/GYMLOG_pruebas/');view_ready(test)
   assert not any(r['id']=='qa-r' for r in json.loads(record(test,db=TEST_STORE)['raw'])['routines'])
   assert any(r['id']=='only-test' for r in json.loads(record(test,db=TEST_STORE)['raw'])['routines'])
   assert record(p,'before-release-v3')==old
   ctx.close()
   print('OK 2.x→3.0: misma URL y base, PRO, aviso, historial, sesión pendiente, ajustes, papelera, respaldo, reaperturas, offline y pruebas aisladas.')
   # Legacy production storage can be recovered independently of the test key.
   for legacy in ('localStorage','sessionStorage'):
    ctx=browser.new_context(service_workers='block');seed(ctx,FIXTURE,legacy=legacy)
    p=ctx.new_page();p.goto(prod);view_ready(p);fields(p)
    assert json.loads(record(p,'before-release-v3')['raw'])==FIXTURE
    p.reload();view_ready(p);fields(p);ctx.close()
   print('OK formato antiguo de producción en LocalStorage y SessionStorage.')
   # New profile: test data is never read, and later launches do not create a false old backup.
   ctx=browser.new_context(service_workers='block');seed(ctx)
   p=ctx.new_page();p.goto(prod);view_ready(p)
   p.reload();view_ready(p)
   data=json.loads(record(p)['raw'])
   assert not data['sessions'] and not any(r['id']=='only-test' for r in data['routines'])
   assert record(p,'before-release-v3') is None
   p.goto(base+'/ambito-incorrecto/')
   expect(p.locator('#main')).to_contain_text('dirección de producción')
   p.goto(prod);view_ready(p)
   scope_record=record(p);assert scope_record['revision']>=2
   ctx.close()
   print('OK arranque limpio, sin rescatar pruebas ni abrir la base desde una ruta equivocada.')
   # A corrupt production database must not be overwritten or silently seeded from a legacy copy.
   ctx=browser.new_context(service_workers='block',accept_downloads=True);seed(ctx,FIXTURE)
   p=ctx.new_page();p.goto(prod);view_ready(p)
   broken=p.evaluate("""key=>new Promise((resolve,reject)=>{
    const req=indexedDB.open(key,1);req.onsuccess=()=>{
     const d=req.result, tx=d.transaction('records','readwrite'), store=tx.objectStore('records'), query=store.get('current');
     let broken;query.onsuccess=()=>{broken={...query.result,raw:'{produccion-no-valida'};store.put(broken,'current')};
     tx.oncomplete=()=>{d.close();resolve(broken)};tx.onabort=()=>reject(tx.error);
    };
   })""",STORE)
   p.reload()
   expect(p.locator('#main')).to_contain_text('Se han conservado sin sustituirlos')
   assert record(p)==broken
   with p.expect_download() as recovery:p.locator('#recoverDownload').click()
   assert Path(recovery.value.path()).read_text()==broken['raw']
   assert json.loads(record(p,'before-release-v3')['raw'])==FIXTURE
   ctx.close();browser.close()
   print('OK registro inválido: sin borrado ni sustitución; descarga de recuperación disponible.')
  server.shutdown()


if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--public',required=True,type=Path,help='Checkout auténtico de producción 2.x')
 parser.add_argument('--chromium',default=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 args=parser.parse_args()
 run(args.public.resolve(),args.chromium)
