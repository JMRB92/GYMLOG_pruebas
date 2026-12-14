"""Public link and downloadable QR agree; installations use the official icon files."""
import json,os
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('GYMLOG_TEST_URL','http://127.0.0.1:8765/')
PUBLIC='https://jmrb92.github.io/GYMLOG/'
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('GYMLOG_CHROMIUM_PATH'))
 ctx=browser.new_context(viewport={'width':320,'height':660},is_mobile=True,has_touch=True,accept_downloads=True,service_workers='block')
 ctx.add_init_script("""Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{window.copiedGym=text;}}});
  Object.defineProperty(navigator,'share',{configurable:true,value:async data=>{window.sharedGym=data;}});""")
 page=ctx.new_page();page.goto(BASE)
 page.locator('#nav [data-page="home"]').wait_for()
 if page.locator('#privacyAccept').count():page.locator('#privacyAccept').click()
 share=page.get_by_role('button',name='Compartir GYM LOG',exact=True);share.click()
 modal=page.get_by_role('dialog',name='Compartir GYM LOG')
 expect(modal.get_by_role('button',name='Seleccionar enlace')).to_have_count(0)
 expect(modal.get_by_role('textbox',name='Enlace a GYM LOG')).to_have_value(PUBLIC)
 expect(modal.get_by_role('button',name='Cerrar')).to_be_focused()
 qr=modal.get_by_role('img',name='Código QR para abrir GYM LOG')
 assert qr.evaluate("async im=>{await im.decode();return [im.naturalWidth,im.naturalHeight]}")==[370,370]
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
 with page.expect_download() as download:modal.get_by_role('link',name='Descargar QR').click()
 assert Path(download.value.path()).read_bytes()==Path('assets/share-gymlog-qr.png').read_bytes()
 modal.get_by_role('button',name='Copiar enlace').click()
 expect(modal.get_by_role('status')).to_have_text('Enlace copiado.')
 assert page.evaluate('window.copiedGym')==PUBLIC
 modal.get_by_role('button',name='Compartir',exact=True).click()
 assert page.evaluate('window.sharedGym.url')==PUBLIC
 page.evaluate("Object.defineProperty(navigator,'share',{value:undefined})")
 modal.get_by_role('button',name='Compartir',exact=True).click()
 expect(modal.get_by_role('status')).to_contain_text('Usa «Copiar enlace» o «Descargar QR»')
 page.keyboard.press('Escape');expect(modal).to_have_count(0);expect(share).to_be_focused()
 manifest_url=page.locator('link[rel="manifest"]').get_attribute('href')
 assert manifest_url=='manifest.webmanifest?v=official-logo'
 manifest=page.request.get(urljoin(BASE,manifest_url)).json()
 assert manifest['id']==manifest['start_url']==manifest['scope']=='./'
 icons=[(x['src'],int(x['sizes'].split('x')[0])) for x in manifest['icons']]
 icons.append((page.locator('link[rel="apple-touch-icon"]').get_attribute('href'),180))
 icons.append((page.locator('link[rel="icon"]').get_attribute('href'),32))
 for src,width in icons:
  assert src.endswith('?v=official-logo')
  assert page.evaluate("async src=>{const im=new Image();im.src=src;await im.decode();return [im.naturalWidth,im.naturalHeight]}",src)==[width,width]
 browser.close()
print('Panel Compartir, copiar, compartir, QR descargable e iconos comprobados en Chromium.')
