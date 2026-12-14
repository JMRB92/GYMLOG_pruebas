import {readFileSync} from 'node:fs';import {test} from 'node:test';import assert from 'node:assert/strict';await import('../js/catalog.js');
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8'), C=globalThis.GymCatalog, html=read('index.html'), rows=JSON.parse(html.match(/id="embeddedCatalog">([\s\S]*?)<\/script>/)[1]), source=JSON.parse(read('data/tamadu/exercises.json')).exercises, images=JSON.parse(read('data/tamadu/ex_images.json'));
test('Catálogo completo de Tamadu, incluidas imágenes individuales y secuencias',()=>{C.validate(rows);assert.deepEqual(rows.map(x=>x.tamaduId),source.map(x=>x.id));for(const r of rows){const i=images[r.tamaduId]||{},p=i.start||i.single||i.steps?.[0];const v=C.visual(r);if(p)assert.equal(v.image,'https://tamadu.app/'+p);else if(v.image){assert.equal(v.image,'assets/review-exercises/'+r.id+'-inicio.webp');assert.equal(v.end,'assets/review-exercises/'+r.id+'-final.webp');}else assert.equal(v.end,'');assert.equal(r.name,source.find(x=>x.id===r.tamaduId).n.es);}});
test('No recuperar catálogos antiguos',()=>{assert.ok(!html.includes("fetch('data/exercises-master.json')"));assert.ok(!html.includes("fetch('data/exercises-fallback.json')"));assert.ok(!read('sw.js').includes('exercises-fallback.json'));});

test('Búsqueda por palabras independientes, músculos y acentos',()=>{const r={name:'Press de banca',equipment:'Barra',primary:['Pectoral mayor']};assert.ok(C.search(r,'barra pectoral préss'));assert.ok(!C.search(r,'mancuerna'));});
test('Diferencias independientes de peso y repeticiones en series comparables',()=>{
 const a={weight:60,reps:10,completed:true};
 const changes=(b,unit='kg',oldUnit='kg')=>C.seriesChanges({...a,...b},a,unit,oldUnit);
 assert.deepEqual(changes({weight:62.5,reps:8}),[{direction:'up',label:'+2.5 kg'},{direction:'down',label:'−2 reps'}]);
 assert.deepEqual(changes({weight:57.5,reps:11}),[{direction:'down',label:'−2.5 kg'},{direction:'up',label:'+1 reps'}]);
 assert.deepEqual(changes({weight:55}),[{direction:'down',label:'−5 kg'}]);
 assert.deepEqual(changes({weight:55},'lb','lb'),[{direction:'down',label:'−5 lb'}]);
 for(const x of [{},{weight:null},{weight:''},{weight:55,completed:false},{weight:55,type:'drop'},{weight:55,assistance:1}])assert.deepEqual(changes(x),[]);
 assert.deepEqual(changes({weight:55},'kg','lb'),[]);
 assert.deepEqual(changes({weight:55},'kg','unknown'),[]);
 assert.deepEqual(changes({weight:60.0001}),[]);
});
