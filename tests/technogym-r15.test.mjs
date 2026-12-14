import {readFileSync,existsSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
await import('../js/technogym-final.js');
await import('../js/catalog.js');
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const C=globalThis.GymCatalog, html=read('index.html'),sw=read('sw.js');
const original=JSON.parse(html.match(/id="embeddedCatalog">([\s\S]*?)<\/script>/)[1]);
const old=JSON.parse(read('data/technogym-r14.json')),report=JSON.parse(read('data/technogym-r15.json'));
const newrows=C.pilot.filter(x=>x.illustrationKind==='original-schematic');
const prior=C.pilot.filter(x=>x.illustrationKind==='original-schematic-with-licensed-alternative');
const schematics=[...prior,...newrows];
const all=[...original,...C.pilot],app=all.map(C.toApp);
const hash=s=>createHash('sha256').update(s).digest('hex');
test('85 fichas Technogym con los 72 identificadores históricos',()=>{
 assert.equal(C.pilot.length,85);assert.equal(newrows.length,56);assert.equal(prior.length,15);
 assert.deepEqual(newrows.map(x=>x.id).sort(),old.pending.slice().sort());
 assert.equal(report.r13_pending_integration,0);assert.equal(new Set(all.map(x=>x.id)).size,all.length);C.validate(all);
 assert.equal(app.filter(x=>x.id.startsWith('technogym-')&&C.visual(x).image).length,85);
});
test('Los 142 SVG históricos conservan su integridad y quedan fuera de las fichas',()=>{
 const paths=[],hashes=[];for(const x of schematics){const v=C.visual(x);assert.match(v.image,/^assets\/technogym\//);assert.equal(v.end,'');assert.notEqual(x.localImage,x.localImageFinal);
 for(const [p,phase] of [[x.localImage,'INICIAL'],[x.localImageFinal,'FINAL']]){assert.match(p,/^assets\/exercises\/technogym-[a-z0-9-]+-(inicio|final)\.svg$/);assert.ok(existsSync(new URL('../'+p,import.meta.url)));const svg=read(p);assert.ok(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg"'));assert.ok(svg.includes('POSICIÓN '+phase));assert.ok(svg.includes('<title>'));assert.ok(!/<script|<image\b|\bonload\s*=|<foreignObject|\bhref\s*=/i.test(svg));paths.push(p);hashes.push(hash(svg));}}
 assert.equal(new Set(paths).size,142);assert.equal(new Set(hashes).size,142);
});
test('El precache incluye las referencias y usa la imagen oficial de la máquina MG46',()=>{
 assert.ok(sw.includes('gymlog-test-v3-review'));assert.ok(sw.includes(html.match(/js\/catalog\.js\?v=[a-z-]+/)[0]));for(const x of schematics)for(const p of [x.localImage,x.localImageFinal])assert.ok(!sw.includes('"./'+p+'"'),p);assert.ok(sw.includes('./js/technogym-final.js'));assert.ok(!sw.includes('./assets/exercises/technogym-mg46.webp'));assert.match(C.visual(C.pilot[0]).image,/^assets\/technogym\//);
});
test('Las 15 fichas R14 conservan las dos imágenes Tamadu y atribuciones',()=>{
 for(const x of old.new){const y=prior.find(r=>r.id===x.id);assert.ok(y);for(const k of ['name','modelCode','image','imageFinal','licenseUrl','illustrationSourceId','instructions','group','equipment'])assert.deepEqual(y[k],x[k]);assert.ok(y.source.includes('CC BY-SA 4.0'));assert.equal(C.media(y),x.image);assert.match(C.visual(C.toApp(y)).image,/^assets\/technogym\//);}
 assert.ok(html.includes('Ver ilustración Tamadu original (internet)'));assert.ok(html.includes('Posición final Tamadu'));
});
test('Las 56 fichas nuevas contienen instrucciones, errores, músculos y metadatos de modelos',()=>{
 for(const x of newrows){assert.ok(x.instructions.length>70,x.id);assert.ok(x.commonErrors.length>=2,x.id);assert.ok(x.primary.length);assert.ok(x.muscleIds.length);assert.ok(x.modelReferences.some(r=>r.codigo===x.modelCode));assert.ok(x.pageUrl.startsWith('https://www.technogym.com/'));assert.ok(C.search(x,x.modelCode));assert.ok(C.search(x,'Technogym '+x.group));assert.ok(x.source.includes('No son fotografías'));assert.ok(x.illustrationGeneric);assert.equal(C.toApp(x).isExcel,true);}
});
test('Cuatro variantes sin evidencia específica siguen distinguidas',()=>{
 const pending=schematics.filter(x=>!x.specificReferenceDocumented).map(x=>x.id).sort();assert.deepEqual(pending,['technogym-cable-fly-low','technogym-cable-pull-through','technogym-cable-wrist-curl','technogym-cable-wrist-extension']);assert.deepEqual(report.r13_specific_evidence_pending.slice().sort(),pending);assert.ok(html.includes('Evidencia específica pendiente'));
});
test('Las fichas no incrustan vídeo y siguen rechazando medios desconocidos por ID',()=>{
 for(const x of C.pilot){const a=C.toApp(x);assert.equal(a.referenceVideoUrl,'');assert.equal(C.visual(a).demo,'');assert.equal(C.media({...x,image:'https://example.com/image.jpg'}),'');assert.equal(C.media({...x,image:'assets/exercises/otro.svg'}),'');}
 assert.ok(!newrows.some(x=>x.video||x.videoUrl||x.referenceVideoUrl));assert.equal(report.video_changes,0);
});
test('Todos los IDs mantienen vinculación independiente y búsquedas por modelo',()=>{
 for(const x of C.pilot){assert.equal(C.match({referenceExerciseId:x.id},app).id,x.id);assert.equal(C.canonicalId(x.id,app),x.id);}
 for(const r of prior){const generic=app.find(x=>x.id===r.illustrationSourceId);assert.ok(generic);assert.equal(C.match({referenceExerciseId:generic.id},app).id,generic.id);}
});
test('Filtros Technogym, equipo, grupo y paginación conservados; fichas locales visibles',()=>{
 for(const s of ['libTechnogym','libEquipment','libGroup','linkExerciseTechnogym','linkExerciseEquipment','linkExerciseGroup','glLibraryPage','Otros modelos compatibles','Imagen de la máquina'])assert.ok(html.includes(s),s);
 for(const g of ['Pectorales','Espalda','Hombros','Bíceps','Tríceps','Cuádriceps','Glúteos','Gemelos','Abdominales','Abductores','Aductores','Antebrazos','Femoral o isquiotibiales'])assert.ok(C.pilot.some(x=>x.group===g));
});
