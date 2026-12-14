import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

await import('../js/technogym-final.js');
await import('../js/catalog.js');

const read=path=>readFileSync(new URL('../'+path,import.meta.url));
const {references,exercises}=globalThis.GymTechnogym;
const catalog=globalThis.GymCatalog;

test('Las 85 fichas, incluidas las 72 históricas, conservan un ID único',()=>{
  const historical=JSON.parse(read('data/technogym-r18-references.json'));
  assert.equal(exercises.length,13);
  assert.deepEqual(Object.keys(references).sort(),catalog.pilot.map(row=>row.id).sort());
  assert.equal(catalog.validate(catalog.pilot).length,85);
  for(const id of Object.keys(historical))assert.ok(id in references,id);
  const embedded=JSON.parse(read('index.html').toString().match(/id="embeddedCatalog">([\s\S]*?)<\/script>/)[1]);
  const imageOf=row=>catalog.visual(row).image;
  const drafts=embedded.filter(row=>imageOf(row).startsWith('assets/review-exercises/'));
  assert.equal(drafts.length,257);
  assert.equal(embedded.filter(row=>imageOf(row)&&!imageOf(row).startsWith('assets/review-exercises/')).length+catalog.pilot.length,414);
});

test('Cada ficha tiene foto auténtica de equipo, y distingue ejecución cuando hay evidencia',()=>{
  const sw=read('sw.js').toString();
  const origins=new Set(['webapi-prod.technogym.com','cdnmedia.mywellness.com','cmsmedia.mywellness.com','i.ytimg.com','mdpi-res.com','www.jssm.org','www.frontiersin.org','cdn.ncbi.nlm.nih.gov','img.archiexpo.com','www.youtube.com']);
  assert.deepEqual(globalThis.GymTechnogym,JSON.parse(read('data/technogym-final.json')));
  let execution=0;
  for(const row of catalog.pilot){
    const refs=references[row.id];
    assert.ok(refs.equipment.some(media=>media.image),row.id);
    if(refs.execution.some(media=>media.image))execution++;
    const cover=catalog.visual(row);
    if(cover.kind==='execution')assert.equal(cover.image,refs.execution.find(media=>media.image).image);
    assert.equal(cover.kind,refs.execution.some(media=>media.image)?'execution':'equipment');
    assert.match(cover.image,/^assets\/technogym\/[a-f0-9]{20}\.webp$/);
    for(const media of [...refs.equipment,...refs.execution]){
      if(!media.image)continue;
      assert.ok(origins.has(new URL(media.url).hostname),media.url);
      assert.match(media.originalSha256,/^[a-f0-9]{64}$/);
      const data=read(media.image);
      assert.equal(data.subarray(8,12).toString(),'WEBP',media.image);
      assert.ok(sw.includes('./'+media.image),media.image);
    }
  }
  assert.equal(execution,85);
  assert.ok(catalog.search(catalog.pilot.find(x=>x.id==='technogym-chest-press'),'MK70EH'));
});

test('Cada ficha enlaza una demostración externa con fuente, y conserva los minutos contrastados',()=>{
  for(const [id,row] of Object.entries(references)){
    const selected=row.youtube.filter(video=>video.selected);
    assert.equal(selected.length,1,id);
    const [video]=selected;
    assert.equal(video.httpStatus,200,id);
    assert.match(video.url,/^https:\/\/www\.youtube\.com\/watch\?v=[\w-]{11}(&t=\d+s)?$/);
    assert.ok(video.title&&video.publisher&&video.match,id);
    if(video.url.includes('uqjI986tu6M'))assert.match(video.url,/&t=\d+s$/);
  }
  assert.ok(references['technogym-chest-press'].youtube.some(x=>x.selected&&x.official));
  assert.ok(read('sw.js').includes('./js/technogym-final.js'));
  assert.ok(read('index.html').includes('rel="noopener noreferrer"'));
});
