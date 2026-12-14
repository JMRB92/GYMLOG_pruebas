import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');
const GymStats = new Function(read('js/stats.js') + ';return globalThis.GymStats')();
const source = read('index.html').match(/^function previousSetLabel\(.*$/m)[0];
const previousSetLabel = new Function('GymStats', source + ';return previousSetLabel')(GymStats);

test('Anterior muestra kg en datos antiguos sin alterar el registro ni mezclar unidades', () => {
    const sets = [{weight:42.5,reps:10,completed:true},{weight:20,reps:12,completed:false}];
    const previous = {sets,session:{}};
    const original = JSON.stringify(previous);
    assert.equal(previousSetLabel(previous,0),'42.5 kg × 10');
    assert.equal(JSON.stringify(previous),original);
    assert.equal(GymStats.unitOf(previous.session),'unknown');
    assert.equal(GymStats.weightFor(42.5,'unknown','kg'),'');
    assert.equal(previousSetLabel({sets,session:{weightUnit:'kg'}},0),'42.5 kg × 10');
    assert.equal(previousSetLabel({sets,session:{weightUnit:'lb'}},0),'42.5 lb × 10');
    assert.equal(previousSetLabel(previous,1),'—');
});
