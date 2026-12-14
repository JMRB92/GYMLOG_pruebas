#!/usr/bin/env python3
"""Build a non-deploying GYM LOG release directory from the test checkout."""
import argparse
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_DIRS = ('assets', 'config', 'css', 'data', 'js')
RUNTIME_FILES = ('index.html', 'sw.js', 'manifest.webmanifest', 'apple-touch-icon.png',
                 'assets-gymlog247-qr.png', 'doblejota-logo.png', 'favicon-32.png',
                 'favicon.svg', 'gym-log-logo.png', 'icon-192.png', 'icon-512.png',
                 'icon-512-maskable.png', 'LICENSE')


def once(text, needle, replacement):
    if text.count(needle) != 1:
        raise ValueError(f'La plantilla de lanzamiento ha cambiado: {needle[:110]}')
    return text.replace(needle, replacement, 1)


def build(dest):
    if dest.exists():
        raise FileExistsError('Usa un directorio de salida nuevo; nunca se sobrescribe una instalación.')
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    html = once(html, "(()=>{'use strict';", """(()=>{'use strict';
const releasePath=/^\\/GYMLOG(?:\\/index\\.html|\\/)?$/;
const releaseHost=location.origin==='https://jmrb92.github.io'||['localhost','127.0.0.1','[::1]'].includes(location.hostname);
if(!releaseHost||!releasePath.test(location.pathname)){
 document.querySelector('#main').textContent='Esta compilación de GYM LOG solo funciona en su dirección de producción.';
 return;
}""")
    html = once(html, "name='gymlog-v3-test-db'", "name='gymlog-v2-production'")
    start = html.index('async function readLegacyGymStore(factory){')
    end = html.index('async function load(){', start)
    html = html[:start] + """function readLegacyGymData(storage){
 return storage.getItem('gymlog_db');
}
""" + html[end:]
    html = once(html, 'let raw=(await readLegacyGymStore(indexedDB))?.raw??readLegacyGymData(localStorage);',
                'let raw=readLegacyGymData(localStorage);')
    # One immutable pre-release snapshot, in the same revision-controlled transaction.
    html = once(html, 'function commitGymState(connection,expected,raw,{backup=false}={}){',
                'function commitGymState(connection,expected,raw,{backup=false,releaseSnapshot=undefined}={}){')
    html = once(html, "    store.put(result,'current');", """    if(releaseSnapshot!==undefined){
     const checkpoint=store.get('release-v3-checked');
     checkpoint.onsuccess=()=>{try{
      if(checkpoint.result)return;
      if(releaseSnapshot!==null)store.put(previous||{revision:0,raw:releaseSnapshot,savedAt:new Date().toISOString()},'before-release-v3');
      store.put(true,'release-v3-checked');
     }catch(e){error=e;tx.abort()}};
    }
    store.put(result,'current');""")
    html = once(html, 'if(!await save(recoveryRaw!==null&&JSON.stringify(db)!==recoveryRaw))return false;',
                'if(!await save(recoveryRaw!==null&&JSON.stringify(db)!==recoveryRaw,recoveryRaw))return false;')
    html = once(html, 'async function save(backup=false){',
                'async function save(backup=false,releaseSnapshot=undefined){')
    html = once(html, 'commitGymState(storeConnection,storeRevision,raw,{backup})',
                'commitGymState(storeConnection,storeRevision,raw,{backup,releaseSnapshot})')
    html = once(html, '<button data-action="backup">Descargar copia de seguridad</button>',
                '<button data-action="backup">Descargar copia de seguridad</button><button class="secondary" data-action="backup-pre-release">Descargar copia anterior a GYM LOG 3.0</button>')
    html = once(html, "else if(a==='backup-no-photos')", """else if(a==='backup-pre-release'){try{
 const before=await readGymState(storeConnection,'before-release-v3');
 if(!before){alert('No hay una copia anterior a GYM LOG 3.0 en este dispositivo.');return}
 const snapshot=validateGymData(before.raw);
 if(snapshot.photos?.length&&!confirm('Esta copia incluye fotografías privadas sin cifrar. ¿Descargarla?'))return;
 download(JSON.stringify({...snapshot,format:'gymlog-backup',exportedAt:now()}),'gymlog-antes-de-3.0.json','application/json');
 }catch(e){alert('No se pudo leer la copia anterior. No se han cambiado tus datos.')}}
else if(a==='backup-no-photos')""")
    # Keep production's PRO and privacy keys; new local-only tools get their own non-test keys.
    html = html.replace('gymlog_test_', 'gymlog_')
    if any(key in html for key in ('gymlog_pruebas_db', 'gymlog-pruebas-v2', 'gymlog-v3-test-db', 'gymlog_test_')):
        raise ValueError('El paquete de producción no puede contener claves de pruebas.')
    html = once(html, '<title>GYM LOG 3.0 · Pruebas</title>', '<title>GYM LOG 3.0</title>')
    html = once(html, 'aria-label="Versión 3.0 de pruebas">v3.0 · Pruebas', 'aria-label="Versión 3.0">v3.0')
    sw = (ROOT / 'sw.js').read_text(encoding='utf-8')
    sw = once(sw, "const CACHE='gymlog-test-v3-review-share-qr-logo';",
              "const CACHE='gymlog-production-v3.0-release-1';")
    sw = once(sw, "const MEDIA='gymlog-test-tamadu-media-r18';", "const MEDIA='gymlog-tamadu-media-r18';")
    sw = once(sw, "k.startsWith('gymlog-test-')", "k.startsWith('gymlog-production-')")
    # Abort installation on a wrong scope before any production cache is opened.
    sw = once(sw, 'event.waitUntil(caches.open(CACHE)', """const scope=new URL(self.registration.scope);
 const host=scope.origin==='https://jmrb92.github.io'||['localhost','127.0.0.1','[::1]'].includes(scope.hostname);
 if(!host||scope.pathname!=='/GYMLOG/'){event.waitUntil(Promise.reject(Error('Ámbito de producción no autorizado')));return}
 event.waitUntil(caches.open(CACHE)""")
    manifest = json.loads((ROOT / 'manifest.webmanifest').read_text(encoding='utf-8'))
    manifest.update(name='GYM LOG 3.0', short_name='GYM LOG', version='3.0')
    if any(manifest.get(k) != './' for k in ('id', 'start_url', 'scope')):
        raise ValueError('No se puede cambiar la identidad de la aplicación instalada.')
    dest.mkdir(parents=True)
    for folder in RUNTIME_DIRS:
        shutil.copytree(ROOT / folder, dest / folder)
    for name in RUNTIME_FILES:
        shutil.copy2(ROOT / name, dest / name)
    (dest / 'index.html').write_text(html, encoding='utf-8')
    (dest / 'sw.js').write_text(sw, encoding='utf-8')
    (dest / 'manifest.webmanifest').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    food = dest / 'js/food.js'
    food.write_text(food.read_text(encoding='utf-8').replace('gymlog_test_', 'gymlog_'), encoding='utf-8')
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    print(build(parser.parse_args().output.resolve()))
