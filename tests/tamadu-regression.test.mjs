import {readFileSync} from 'node:fs';import {test} from 'node:test';import assert from 'node:assert/strict';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8'),html=read('index.html'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1],rows=JSON.parse(html.match(/id="embeddedCatalog">([\s\S]*?)<\/script>/)[1]),defs=JSON.parse(read('data/routines.json'));
test('Arranque: sintaxis y selectores múltiples',()=>{new Function(script);assert.equal([...script.matchAll(/(?<!\$)\$\([^;\n]{0,180}?\)\.forEach\(/g)].length,0)});
test('Todas las posiciones de plantillas apuntan al catálogo',()=>{const ids=new Set(rows.map(r=>r.id));for(const r of defs)for(const d of r.days)for(const e of d.exercises){assert.ok(ids.has(e.exerciseId),e.name);assert.ok(ids.has(e.referenceExerciseId),e.name)}});

test('Las plantillas no duplican IDs de posiciones',()=>{for(const r of defs)for(const d of r.days)assert.equal(new Set(d.exercises.map(e=>e.id)).size,d.exercises.length,r.name+' '+d.name);assert.ok(script.includes('const oldEx=originals[j]'));});
