"""Actual image decoding, HTTP diagnostics, catalogue cards and details."""
import json, os
from playwright.sync_api import sync_playwright
URL=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    ctx=browser.new_context(viewport={'width':390,'height':844})
    page=ctx.new_page()
    page.goto(URL,wait_until='domcontentloaded')
    page.wait_for_selector('#nav [data-page="library"]',timeout=30000)
    if page.locator('#privacyAccept').count(): page.locator('#privacyAccept').click()
    data=page.evaluate("""() => [...JSON.parse(document.getElementById('embeddedCatalog').textContent),...GymCatalog.pilot].map(r=>({id:r.id,name:r.name,...GymCatalog.visual(r)}))""")
    tamadu=[r for r in data if r['id'].startswith('tamadu-') and r['image']]
    tg=[r for r in data if r['id'].startswith('technogym-')]
    assert len(tamadu)==329 and len(tg)==85
    urls=page.evaluate("""rows=>[...new Set(rows.flatMap(r=>[r.image,r.end]).filter(Boolean).concat(Object.values(GymTechnogym.references).flatMap(r=>[...r.execution,...r.equipment].map(m=>m.image).filter(Boolean))))]""",data)
    result=page.evaluate("""async urls=>{
      const results=[];let cursor=0;
      await Promise.all(Array.from({length:12},async()=>{while(cursor<urls.length){
        const url=urls[cursor++];const img=new Image();img.referrerPolicy='no-referrer';
        let error='';try{img.src=url;await Promise.race([img.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('timeout')),12000))]);if(!img.naturalWidth)throw Error('empty image')}catch(e){error=String(e)}
        results.push({url,width:img.naturalWidth,height:img.naturalHeight,error});
      }}));return results;
    }""",urls)
    failed=[x for x in result if x['error']]
    print(json.dumps({'total':len(result),'decoded':len(result)-len(failed),'failed':failed},ensure_ascii=False),flush=True)
    page.locator('#nav [data-page="library"]').click()
    for row in [tamadu[0],tg[0]]:
        page.locator('#libSearch').fill(row['name'])
        card=page.locator('.gl-library-card').filter(has=page.locator('button.exercise-open[data-exercise-id="'+row['id']+'"]')).first
        card.wait_for()
        thumb=card.locator('img.exercise-cover')
        assert thumb.evaluate("async i=>{await i.decode();return i.naturalWidth>0&&!i.src.includes('sin-imagen')}"),row['id']
        card.locator('button.exercise-open').click()
        detail=page.locator('#exerciseDetailImage')
        assert detail.evaluate("async i=>{await i.decode();return i.naturalWidth>0&&!i.src.includes('sin-imagen')}"),row['id']
        page.locator('#exerciseDetailClose').click()
    assert not failed, f'{len(failed)} imágenes no decodificadas'
    browser.close()
