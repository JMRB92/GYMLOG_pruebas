"""Chromium: catalog, local photo, filters, existing data and PWA media."""
import os,json,pathlib,re
from playwright.sync_api import sync_playwright,expect
URL=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
root=pathlib.Path(__file__).resolve().parents[1]
report=json.loads((root/'data/technogym-r15.json').read_text())
final=json.loads((root/'data/technogym-final.json').read_text())
rows=report['new']+report['prior_15_with_local_schematics']+final['exercises']
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'),args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    ctx.route('https://tamadu.app/**',lambda r:r.abort())
    fixture={'library':[],'routines':[{'id':'personal-r15','name':'Personal','active':True,'isTemplate':False,'days':[{'id':'d1','name':'Día','exercises':[]}]}],'sessions':[{'id':'history-r15','status':'completed','completedAt':'2026-10-15T17:30:00Z','routineNameSnapshot':'Personal','dayNameSnapshot':'Día','exercises':[{'id':'e1','exerciseId':'tamadu-129','exerciseNameSnapshot':'Press','sets':[{'weight':60,'reps':10,'completed':True}]}]}],'activeSession':None,'settings':{'unit':'kg','backupReminder':{'mode':'never','until':0}}}
    ctx.add_init_script("if(!localStorage.getItem('gymlog_pruebas_db'))localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(fixture))+");")
    page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(URL,wait_until='domcontentloaded');expect(page.locator('#nav [data-page="library"]')).to_be_visible(timeout=20000)
    if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
    page.locator('#nav [data-page="library"]').click()
    expect(page.locator('#libTechnogym')).to_have_count(0)
    result_count=page.locator('.gl-library-controls + .muted.small')
    def displayed_total():
        match=re.search(r'(\\d+)\\s+ejercicios',result_count.inner_text())
        assert match,result_count.inner_text()
        return int(match.group(1))
    total=displayed_total()
    assert total>=85,total
    seen=set();pages=(total+23)//24
    for i in range(pages):
        expect(page.locator('.gl-library-card')).to_have_count(24 if i<pages-1 else total-24*(pages-1))
        seen.update(page.locator('.gl-library-card button.exercise-open').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.exerciseId)'))
        if i<pages-1:page.locator('[data-action="lib-next"]').first.click()
    expected_ids={r['id'] for r in rows}|{'technogym-mg46'}
    assert len(seen)==total and expected_ids.issubset(seen),(len(seen),total,expected_ids-seen)
    for id in ['technogym-chest-press','technogym-leg-extension','technogym-cable-wrist-curl','technogym-mg46','technogym-indoor-rowing']:
        row=next((x for x in rows if x['id']==id),None)
        page.locator('#libSearch').fill(row['name'].split(' · ')[0] if row else 'Technogym MG46')
        page.locator(f'button.exercise-open[data-exercise-id="{id}"]').click()
        modal=page.locator('#exerciseDetailBackdrop');expect(modal).to_be_visible();img=page.locator('#exerciseDetailImage')
        if row:
            expect(modal).to_contain_text('Imagen de la máquina');expect(modal).to_contain_text(row['modelCode'])
            if row.get('illustrationSourceId','').startswith('tamadu-'):expect(modal).to_contain_text('CC BY-SA 4.0')
            if row.get('specificReferenceDocumented') is False:expect(modal).to_contain_text('Evidencia específica pendiente')
        else:
            expect(modal.get_by_role('link',name='Ficha oficial Technogym')).to_have_attribute('href','https://www.technogym.com/es-ES/product/pure-strength-seated-calf_MG46.html')
        assert img.evaluate('async img=>{await img.decode();return img.naturalWidth>0}')
        expect(modal.get_by_role('link',name='Ver ejecución en YouTube')).to_be_visible()
        page.locator('#exerciseDetailClose').click()
    for exercise_id, name in (('technogym-shoulder-press', 'Press de hombros'), ('technogym-cable-wrist-curl', 'Flexión de muñeca')):
        page.locator('#libSearch').fill(name)
        page.locator(f'button.exercise-open[data-exercise-id="{exercise_id}"]').click()
        modal=page.locator('#exerciseDetailBackdrop')
        expect(modal.get_by_text('Demostración del ejercicio',exact=False)).to_be_visible()
        assert modal.locator('#exerciseDetailImage').evaluate('async img=>{await img.decode();return img.naturalWidth>0}')
        expect(modal.get_by_text('Imagen de la máquina',exact=False).first).to_be_visible()
        page.locator('#exerciseDetailClose').click()
    page.locator('#libSearch').fill('');page.locator('#libEquipment').select_option('Polea');count=displayed_total();assert count>0,count;expect(page.locator('.gl-library-card')).to_have_count(min(24,count));expect(result_count).to_contain_text(f'{count} ejercicios · 1–{min(24,count)} de {count}')
    page.locator('#libEquipment').select_option('Todos');page.locator('#libGroup').select_option('Pectorales');count=displayed_total();assert count>0,count;expect(page.locator('.gl-library-card')).to_have_count(min(24,count));expect(result_count).to_contain_text(f'{count} ejercicios · 1–{min(24,count)} de {count}')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    data=page.evaluate("""() => new Promise((resolve,reject)=>{const req=indexedDB.open('gymlog-v3-test-db',1);req.onerror=()=>reject(req.error);req.onsuccess=()=>{const db=req.result;const tx=db.transaction('records','readonly');const read=tx.objectStore('records').get('current');tx.oncomplete=()=>{db.close();resolve(JSON.parse(read.result.raw))}}})""")
    assert any(r['id']=='personal-r15' for r in data['routines']);assert next(s for s in data['sessions'] if s['id']=='history-r15')['exercises'][0]['sets'][0]['weight']==60;assert not errors,errors
    print(f'Chromium: catálogo integrado ({total} ejercicios, {pages} páginas), 85 fichas Technogym esperadas, filtros, ficha oficial MG46, procedencia, historial y diseño móvil: OK.')
    browser.close()
