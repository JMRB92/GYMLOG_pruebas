import {readFileSync,readdirSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
await import('../js/technogym-final.js');
await import('../js/catalog.js');
test('Las 85 posiciones Technogym conservan sus fotos y llevan dos WebP adicionales',()=>{
 const dir = new URL('../assets/technogym-illustrations/',import.meta.url);
 const files=readdirSync(dir).sort();
 const expected=GymCatalog.pilot.flatMap(r=>['inicio','final'].map(phase=>r.id+'-'+phase+'.webp')).sort();
 assert.equal(expected.length,170);
 assert.deepEqual(files,expected);
 assert.ok(GymCatalog.pilot.every(r=>GymCatalog.visual(r).image.startsWith('assets/technogym/')));
 for(const name of files){
  const buf=readFileSync(new URL(name,dir));
  assert.equal(buf.subarray(8,12).toString(),'WEBP',name);
 }
});
