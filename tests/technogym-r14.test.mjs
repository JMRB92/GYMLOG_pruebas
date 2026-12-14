import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
await import('../js/technogym-final.js');
await import('../js/catalog.js');
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const C=globalThis.GymCatalog, html=read('index.html');
const original=JSON.parse(html.match(/id="embeddedCatalog">([\s\S]*?)<\/script>/)[1]);
const report=JSON.parse(read('data/technogym-r14.json'));
const images=JSON.parse(read('data/tamadu/ex_images.json'));
const branded=C.pilot.filter(x=>x.illustrationSourceId?.startsWith('tamadu-'));
test('Regresión R14: se conservan las 15 fichas y los 56 IDs pendientes originales del informe histórico',()=>{
 assert.equal(branded.length,15);assert.ok(C.pilot.length>=16);assert.deepEqual(branded.map(x=>x.id).sort(),report.new.map(x=>x.id).sort());assert.equal(report.pending.length,56);
 assert.equal(new Set([...original,...C.pilot].map(r=>r.id)).size,original.length+C.pilot.length);
 assert.equal(new Set(branded.map(r=>r.illustrationSourceId)).size,15);
 C.validate([...original,...C.pilot]);
});
test('Technogym: cada imagen corresponde al índice licenciado original, sin vídeo',()=>{
 for(const row of branded){const generic=original.find(x=>x.id===row.illustrationSourceId);assert.ok(generic);const indexed=images[generic.tamaduId];assert.equal(row.image,'https://tamadu.app/'+(indexed.start||indexed.single||indexed.steps[0]));assert.equal(row.image,generic.image);assert.equal(row.imageFinal,generic.imageFinal);assert.ok(row.source.includes('CC BY-SA 4.0'));assert.ok(row.modelCode);assert.ok(row.modelReferences.length);const app=C.toApp(row);assert.match(C.visual(app).image,/^assets\/technogym\//);assert.equal(C.visual(app).demo,'');assert.equal(app.referenceVideoUrl,'');assert.equal(C.media({...row,image:'https://example.com/image.webp'}),'');assert.equal(app.pageUrl,row.pageUrl)}
});
test('Technogym: vinculación explícita conserva ID independiente y no altera asociaciones genéricas',()=>{
 const library=[...original,...C.pilot].map(C.toApp);
 for(const row of branded){const generic=library.find(r=>r.id===row.illustrationSourceId);assert.equal(C.match({referenceExerciseId:row.id},library).id,row.id);assert.equal(C.match({referenceExerciseId:generic.id},library).id,generic.id);assert.equal(C.canonicalId(row.id,library),row.id);assert.ok(C.search(row,row.modelCode));}
 assert.equal(C.pilot[0].id,'technogym-mg46');assert.match(C.visual(C.pilot[0]).image,/^assets\/technogym\//);
});
test('Technogym: etiquetado visible y caché de código actualizada',()=>{
 assert.ok(html.includes('Otros modelos compatibles'));assert.ok(html.includes('technogym-final'));assert.ok(read('sw.js').includes(html.match(/js\/catalog\.js\?v=[a-z-]+/)[0]));
});
