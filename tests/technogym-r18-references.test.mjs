import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
await import('../js/catalog.js');
await import('../js/technogym-r18.js');
const refs=globalThis.GymTechnogymReferences, catalog=globalThis.GymCatalog;
test('72 stable IDs; drawings not displayed; MG46 preserved',()=>{assert.equal(catalog.pilot.length,72);assert.deepEqual(Object.keys(refs).sort(),catalog.pilot.map(x=>x.id).sort());for(const row of catalog.pilot){const v=catalog.visual(row);assert.equal(v.image,'');assert.equal(v.demo,'');}});
test('External reference counts and valid origins',()=>{const v=Object.values(refs);assert.equal(v.filter(x=>x.equipment.length).length,71);assert.equal(v.filter(x=>x.execution.length).length,2);assert.equal(v.filter(x=>x.youtube.length).length,45);for(const row of v){for(const x of row.equipment)assert.ok(['webapi-prod.technogym.com','cdnmedia.mywellness.com'].includes(new URL(x.url).hostname));for(const x of row.execution)assert.equal(new URL(x.url).hostname,'cmsmedia.mywellness.com');for(const x of row.youtube)assert.match(x.url,/^https:\/\/www\.youtube\.com\/watch\?v=[\w-]{11}(&t=\d+s)?$/);}});
test('Local reference script in offline cache, only external links in detail',()=>{const h=readFileSync('index.html','utf8'),s=readFileSync('sw.js','utf8');assert.ok(s.includes('gymlog-test-v3-rc3-technogym-r18'));assert.ok(s.includes('./js/technogym-r18.js'));assert.ok(h.includes('${tgResources}'));assert.ok(h.includes('rel="noopener noreferrer"'));});

test('El inventario coincide con el catálogo y los enlaces activos tienen una demostración individual',()=>{
  assert.deepEqual(refs,JSON.parse(readFileSync('data/technogym-r18-references.json','utf8')));
  for(const [id,row] of Object.entries(refs)){
    const selected=row.youtube.filter(x=>x.selected);
    assert.ok(selected.length<=1,id);
    for(const video of selected){
      assert.equal(video.httpStatus,200,id);
      assert.ok(video.title,id);
      assert.doesNotMatch(video.url,/PvwI8tPBVX4|uqjI986tu6M/);
    }
    for(const ref of [...row.equipment,...row.execution]){
      assert.equal(ref.reuse,'external-link-only',id);
      assert.equal(ref.httpStatus,200,id);
    }
  }
  assert.ok(refs['technogym-chest-press'].youtube.some(x=>x.selected&&x.official));
  assert.ok(catalog.search(catalog.pilot.find(x=>x.id==='technogym-chest-press'),'MK70EH'));
});
