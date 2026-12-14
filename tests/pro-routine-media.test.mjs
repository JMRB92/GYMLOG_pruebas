import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
await import('../js/technogym-final.js');
await import('../js/catalog.js');
await import('../js/pro-routine-media.js');
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
test('Suplementos para los 22 posiciones de la plantilla PRO sin mutar ejercicios ni reutilizar enlaces erróneos',()=>{
 const html=read('index.html');
 const db={library:[...JSON.parse(html.match(/id="embeddedCatalog">([\s\S]*?)<\/script>/)[1]),...GymCatalog.pilot].map(GymCatalog.toApp)};
 const a=html.indexOf('const verifiedLegacyReferences'),b=html.indexOf('const FALLBACK_IMAGE=',a);
 const helpers=new Function('db',html.slice(a,b)+';return {matchedCatalogExercise,exerciseMediaReference,missingProExerciseMedia}')(db);
 const r=JSON.parse(read('data/routines.json')).find(r=>r.id==='saaf23izmw4twqx1');
 const snapshot=JSON.stringify(r), supplements=[];
 for(const ex of r.days.flatMap(d=>d.exercises)){
  const ref=helpers.matchedCatalogExercise(ex);
  const old=helpers.exerciseMediaReference(ref);
  const next=helpers.missingProExerciseMedia(ex,ref);
  if(old&&GymCatalog.visual(old).image){assert.equal(next,null);continue;}
  assert.ok(next?.visual.image,ex.name);
  supplements.push(next.visual.image);
  assert.equal(helpers.missingProExerciseMedia({...ex,exerciseId:'tamadu-9'},null),null);
  assert.equal(helpers.missingProExerciseMedia({...ex,id:'personal-slot'},null),null);
  if(next.ref===null)for(const path of [next.visual.image,next.visual.end].filter(Boolean))assert.ok(existsSync(new URL('../'+path,import.meta.url)),path);
 }
 assert.equal(supplements.length,22);
 assert.equal(new Set(supplements).size,21);
 assert.equal(JSON.stringify(r),snapshot);
});
