"""Actual image decoding, HTTP diagnostics, catalogue cards and details."""
import json, os
from playwright.sync_api import sync_playwright
URL=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
def decoded(locator, expected):
    locator.wait_for(state='visible', timeout=15000)
    locator.scroll_into_view_if_needed(timeout=15000)
    return locator.evaluate("""async (i, spec) => {
        let deadline;
        try {
            await Promise.race([i.decode(), new Promise((_, reject) => {
                deadline = setTimeout(() => reject(Error('Imagen no decodificada: ' + i.currentSrc)), 15000);
            })]);
            return i.naturalWidth > 0 &&
                (!spec.noPlaceholder || !i.src.includes('sin-imagen')) &&
                (!spec.contains || i.src.includes(spec.contains)) &&
                (!spec.exact || i.src === spec.exact);
        } finally { clearTimeout(deadline); }
    }""", expected, timeout=15000)

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    page=ctx.new_page()
    page.goto(URL,wait_until='domcontentloaded')
    page.wait_for_selector('#nav [data-page="library"]',timeout=30000)
    if page.locator('#privacyAccept').count(): page.locator('#privacyAccept').click()
    data=page.evaluate("""() => [...JSON.parse(document.getElementById('embeddedCatalog').textContent),...GymCatalog.pilot].map(r=>({id:r.id,name:r.name,...GymCatalog.visual(r)}))""")
    tamadu=[r for r in data if r['id'].startswith('tamadu-') and r['image']]
    tg=[r for r in data if r['id'].startswith('technogym-')]
    drafts=[r for r in tamadu if r["image"].startswith("assets/review-exercises/")]
    assert len(drafts)==257 and len(tamadu)-len(drafts)==329 and len(tg)==85
    assert all(r["end"]==r["image"].replace("-inicio.webp","-final.webp") for r in drafts)
    urls=page.evaluate("""rows=>[...new Set(rows.flatMap(r=>[r.image,r.end]).filter(Boolean).concat(Object.values(GymTechnogym.references).flatMap(r=>[...r.execution,...r.equipment].map(m=>m.image).filter(Boolean))))]""",data)
    print(f"Decodificando {len(urls)} imágenes en Chromium (sin caché PWA)",flush=True)
    result=page.evaluate("""async urls=>{
      const results=[];let cursor=0;
      const workers=Promise.all(Array.from({length:12},async()=>{while(cursor<urls.length){
        const url=urls[cursor++];const img=new Image();img.referrerPolicy='no-referrer';
        let error='';try{img.src=url;await Promise.race([img.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('timeout')),12000))]);if(!img.naturalWidth)throw Error('empty image')}catch(e){error=String(e)}
        results.push({url,width:img.naturalWidth,height:img.naturalHeight,error});
      }}));
      let deadline;
      try {
        await Promise.race([workers,new Promise((_,reject)=>{deadline=setTimeout(()=>reject(Error(`Decodificación incompleta: ${results.length}/${urls.length}`)),180000)})]);
        return results;
      } finally {clearTimeout(deadline);}
    }""",urls)
    failed=[x for x in result if x['error']]
    print(json.dumps({'total':len(result),'decoded':len(result)-len(failed),'failed':failed},ensure_ascii=False),flush=True)
    page.locator('#nav [data-page="library"]').click()
    for row in [next(r for r in tamadu if r not in drafts),tg[0],drafts[0]]:
        page.locator('#libSearch').fill(row['name'])
        card=page.locator('.gl-library-card').filter(has=page.locator('button.exercise-open[data-exercise-id="'+row['id']+'"]')).first
        card.wait_for()
        thumb=card.locator('img.exercise-cover')
        assert decoded(thumb, {'noPlaceholder':True,**({'contains':'assets/technogym-illustrations/'+row['id']+'-inicio.webp'} if row in tg else {})}),row['id']
        card.locator('button.exercise-open').click()
        detail=page.locator('#exerciseDetailImage')
        assert decoded(detail, {'noPlaceholder':True})
        if row in tg:
            assert decoded(detail, {'noPlaceholder':True,'exact':page.evaluate('(src)=>new URL(src,document.baseURI).href',row['image'])})
            for phase in ['inicio','final']:
                illustration=page.locator('[data-illustration-phase="'+phase+'"]')
                assert decoded(illustration, {'contains':'assets/technogym-illustrations/'+row['id']+'-'+phase+'.webp'})
                assert illustration.evaluate('(img)=>img.naturalWidth===820 && img.naturalHeight===820')
        if row in drafts:
            assert decoded(page.locator('.exercise-detail-image[src$="-final.webp"]'), {'noPlaceholder':True,'contains':'assets/review-exercises/'}),row['id']
        page.locator('#exerciseDetailClose').click()
    assert not failed, f'{len(failed)} imágenes no decodificadas'
    ctx.close()
    print('Iniciando recuperación PWA con un perfil histórico aislado',flush=True)
    # A separate old-profile migration, with historical IDs and a resumed session.
    old={'version':1,'library':[{'id':'legacy-personal','name':'Mi ejercicio histórico','group':'Aductores','isCustom':True,'referenceExerciseId':'excel-223'}],
         'routines':[{'id':'legacy-r','name':'Rutina histórica','isTemplate':False,'active':True,'days':[{'id':'legacy-d','name':'Día histórico','exercises':[{'id':'legacy-slot','exerciseId':'legacy-personal','name':'Mi ejercicio histórico','sets':1,'reps':'12','rest':120}]}]}],
         'sessions':[],'activeSession':{'id':'legacy-session','status':'active','routineId':'legacy-r','dayId':'legacy-d','routineNameSnapshot':'Rutina histórica','dayNameSnapshot':'Día histórico','startedAt':'2026-12-01T10:00:00Z','weightUnit':'kg','exercises':[{'id':'legacy-slot','exerciseId':'legacy-personal','name':'Mi ejercicio histórico','exerciseNameSnapshot':'Mi ejercicio histórico','reps':'12','rest':120,'sets':[{'id':'legacy-set','weight':40,'reps':12,'completed':False}]}]},'settings':{'unit':'kg'}}
    legacy=browser.new_context(viewport={'width':390,'height':844},service_workers='allow')
    legacy.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(old))+");")
    p=legacy.new_page()
    p.goto(URL)
    p.wait_for_selector('#nav [data-page="library"]',timeout=30000)
    if p.locator('#privacyAccept').count(): p.locator('#privacyAccept').click()
    p.locator('#quickResume').click()
    img=p.locator('[data-session-exercise="legacy-slot"] .exercise-inline-image')
    assert decoded(img, {'noPlaceholder':True,'contains':'/assets/technogym-illustrations/'}),'Legacy image'
    p.locator('[data-session-exercise="legacy-slot"] .exercise-thumb-btn').click()
    assert decoded(p.locator('#exerciseDetailImage'), {})
    p.locator('#exerciseDetailClose').click()
    p.wait_for_function("() => navigator.serviceWorker.controller?.state === 'activated'",timeout=60000)
    p.reload()
    p.wait_for_selector('#quickResume:visible',timeout=30000)
    # Aceptar no guarda la preferencia: el aviso reaparece después de recargar.
    p.locator('#privacyAccept').wait_for(state='visible',timeout=30000)
    p.locator('#privacyAccept').click()
    p.locator('.modal-backdrop').wait_for(state='hidden',timeout=30000)
    p.locator('#quickResume').click()
    assert decoded(p.locator('[data-session-exercise="legacy-slot"] .exercise-inline-image'), {})
    print('Perfil histórico migrado: miniatura, detalle y recuperación de entrenamiento tras recarga PWA OK',flush=True)
    legacy.close()
    print('Iniciando 27 comprobaciones de imágenes históricas',flush=True)
    # Independent legacy fixtures: exercise IDs and expected media models are fixed,
    # not derived from the application's historical equivalence table.
    equivalents=[('excel-223','technogym-seated-adductor'),('excel-203','technogym-leg-extension'),
        ('excel-204','technogym-hack-squat'),('excel-144','technogym-incline-chest-press'),
        ('excel-181','technogym-lateral-raise'),('excel-180','technogym-reverse-fly'),
        ('excel-225','technogym-seated-abductor'),('excel-217','technogym-hip-thrust'),
        ('excel-97','technogym-prone-leg-curl')]
    import copy
    profile=copy.deepcopy(old)
    profile['library']=[]
    slots=[]
    for i,(historical,model) in enumerate(equivalents):
        custom=copy.deepcopy(old['library'][0])
        custom.update(id=f'legacy-custom-{i}',name=f'Ejercicio histórico {i}',referenceExerciseId=historical)
        profile['library'].append(custom)
        slot=copy.deepcopy(old['activeSession']['exercises'][0])
        slot.update(id=f'legacy-check-{i}',exerciseId=custom['id'],name=custom['name'],
                    exerciseNameSnapshot=custom['name'],referenceExerciseId=historical)
        slot['sets'][0]['id']=f'legacy-series-{i}'
        slots.append(slot)
    profile['activeSession']['exercises']=copy.deepcopy(slots)
    profile['routines'][0]['days'][0]['exercises']=[
        dict(id=x['id'],exerciseId=x['exerciseId'],name=x['name'],referenceExerciseId=x['referenceExerciseId'],
             sets=1,reps='12',rest=120) for x in slots]
    finished=copy.deepcopy(profile['activeSession'])
    finished.update(id='legacy-finished',status='completed',completedAt='2026-12-01T11:00:00Z')
    for x in finished['exercises']:
        x['sets'][0]['completed']=True
    profile['sessions']=[finished]
    check=browser.new_context(viewport={'width':390,'height':844})
    check.add_init_script("if(localStorage.getItem('gymlog_pruebas_db')===null)localStorage.setItem('gymlog_pruebas_db',"+json.dumps(json.dumps(profile))+");")
    p=check.new_page()
    p.goto(URL)
    p.wait_for_selector('#nav [data-page="library"]',timeout=30000)
    p.locator('#privacyAccept').wait_for(state='visible')
    p.locator('#privacyAccept').click()
    expected=p.evaluate("""ids=>Object.fromEntries(ids.map(id=>{
        const row=GymCatalog.pilot.find(r=>r.id===id);
        const refs=GymTechnogym.references[id];
        const primary=[...refs.execution,...refs.equipment].find(m=>m.image);
        return [id,{thumb:new URL('assets/technogym-illustrations/'+id+'-inicio.webp',location.href).href,
                    detail:new URL(primary.image,location.href).href}];
    }))""",[model for _,model in equivalents])
    def assert_image(locator,url,label):
        locator.wait_for(state='visible')
        assert decoded(locator, {'exact':url,'noPlaceholder':True}),label
    p.locator('#quickResume').click()
    for i,(historical,model) in enumerate(equivalents):
        root=p.locator(f'[data-session-exercise="legacy-check-{i}"]')
        assert_image(root.locator('.exercise-inline-image'),expected[model]['thumb'],historical+' entrenamiento')
    p.locator('#nav [data-page="routines"]').click()
    edit=p.locator('[data-action="routine-edit"][data-id="legacy-r"]')
    edit.evaluate("""el=>{for(let node=el.parentElement;node;node=node.parentElement){
        if(node.tagName==='DETAILS'&&!node.open)node.open=true;
    }}""")
    edit.click()
    for i,(historical,model) in enumerate(equivalents):
        p.locator(f'[data-exercise-detail="template"][data-exercise-id="legacy-check-{i}"]').click()
        assert_image(p.locator('#exerciseDetailImage'),expected[model]['detail'],historical+' rutina')
        p.locator('#exerciseDetailClose').click()
    p.locator('#nav [data-page="progress"]').click()
    p.locator('#main [data-go="history"]').click()
    p.locator('[data-action="view-session"][data-id="legacy-finished"]').click()
    for i,(historical,model) in enumerate(equivalents):
        p.locator(f'[data-exercise-detail="history"][data-exercise-id="legacy-check-{i}"]').click()
        assert_image(p.locator('#exerciseDetailImage'),expected[model]['detail'],historical+' historial')
        p.locator('#exerciseDetailClose').click()
        print(f'{historical} -> {model}: entrenamiento, rutina e historial OK',flush=True)
    check.close()
    browser.close()
