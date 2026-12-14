"""Exercise media on the original PRO routine, without changing its prescription."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
URL=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
routine=next(r for r in json.loads(Path('data/routines.json').read_text(encoding='utf-8')) if r['id']=='saaf23izmw4twqx1')
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    page=browser.new_page(viewport={'width':390,'height':844},service_workers='block')
    page.goto(URL)
    page.wait_for_selector('#nav [data-page="routines"]')
    if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
    page.locator('#nav [data-page="more"]').click()
    page.locator('#main [data-go="pro"]').click()
    password=page.locator('#proPassword')
    password.evaluate("(el)=>{for(let p=el.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;}")
    password.fill(json.loads(Path('config/pro-config.json').read_text())['password'])
    page.locator('[data-action="pro-apply"]').click()
    page.locator('#nav [data-page="routines"]').click()
    page.locator(f'[data-action="view-template"][data-id="{routine["id"]}"]').click()
    start_images=[]
    for ex in [e for d in routine['days'] for e in d['exercises']]:
        page.locator(f'#templateBackdrop button[data-exercise-id="{ex["id"]}"]').click()
        expect(page.locator('#exDetailTitle')).to_have_text(ex['name'])
        pict=page.locator('#exerciseDetailImage')
        expect(pict).to_have_count(1)
        src=pict.get_attribute('src')
        assert src and 'sin-imagen' not in src,ex['name']
        start_images.append(src)
        page.locator('#exerciseDetailClose').click()
    assert len(start_images)==36
    assert any("tamadu-1972" in src for src in start_images)
    assert any("alternar-brazos.webp" in src for src in start_images)
    checks=page.evaluate("""async paths=>await Promise.all([...new Set(paths)].map(async path=>{
      const img=new Image();img.referrerPolicy='no-referrer';img.src=path;
      try{await Promise.race([img.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('timeout')),12000))]);return [path,img.naturalWidth>0]}catch(e){return [path,false]}
    }))""",start_images)
    assert all(ok for _,ok in checks),[src for src,ok in checks if not ok]
    browser.close()
