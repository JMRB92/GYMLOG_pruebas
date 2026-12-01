import os
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
def ready(page):
    page.wait_for_selector('#nav [data-page="home"]',timeout=30000)
    if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
def state(page,name):
    return page.evaluate("""name=>new Promise((resolve,reject)=>{const r=indexedDB.open(name,1);r.onerror=()=>reject(r.error);r.onsuccess=()=>{const d=r.result;const tx=d.transaction('records','readonly');const q=tx.objectStore('records').get('current');tx.oncomplete=()=>{d.close();resolve(JSON.parse(q.result.raw))}}})""",name)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    page=ctx.new_page()
    page.goto(BASE);ready(page)
    expect(page.locator('#calendarScroll')).to_be_visible()
    assert page.locator('#calendarScroll').evaluate("e=>!e.closest('details')")
    normal=state(page,'gymlog-pruebas-v2')
    page.goto(BASE+'?demo=1');ready(page)
    expect(page.locator('.gl-demo-banner')).to_be_visible()
    expect(page.locator('#calendarScroll')).to_be_visible()
    expect(page.locator('#calendarScroll .trained')).to_have_count(20)
    assert page.locator('#calendarScroll').evaluate("e=>!e.closest('details')")
    assert page.locator('.gl-primary-start').first.evaluate("e=>!e.closest('details')")
    data=state(page,'gymlog-pruebas-demo-r9')
    assert len(data['sessions'])==20 and all(s['demo'] for s in data['sessions'])
    page.reload();ready(page)
    assert len(state(page,'gymlog-pruebas-demo-r9')['sessions'])==20
    page.goto(BASE);ready(page)
    assert state(page,'gymlog-pruebas-v2')['sessions']==normal['sessions']
    expect(page.locator('.gl-demo-banner')).to_have_count(0)
    browser.close()
