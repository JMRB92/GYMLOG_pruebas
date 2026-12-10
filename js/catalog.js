/* Catálogo maestro local: sin peticiones de red. */
(function(root){
'use strict';
const normalize=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const seatedCalfPhoto='assets/exercises/technogym-mg46.webp';
const pilot=[{
 id:'technogym-mg46',
 name:'Elevación de gemelos sentado · Technogym Seated Calf',
 english:'Pure Strength Seated Calf · MG46',
 group:'Gemelos',equipment:'Máquina / Discos',pattern:'kraft',typeLabel:'Fuerza',
 aliases:['Technogym','MG46','sóleo','gemelos en máquina','máquina de discos'],
 primary:['Sóleo'],secondary:['Gastrocnemio'],muscleIds:[7],secondaryMuscleIds:[15],
 image:seatedCalfPhoto,source:'Foto del MG46 en uso: Wuotan.ua',
 pageUrl:'https://www.technogym.com/es-ES/product/pure-strength-seated-calf_MG46.html',
 instructions:'Siéntate y ajusta la almohadilla sobre los muslos. Apoya la parte delantera de los pies en la plataforma. Eleva los talones y bájalos de forma controlada, con las rodillas flexionadas. Usa el seguro de la máquina al terminar.',
 commonErrors:['Rebotar en la parte baja.','Levantar la parte delantera del pie de la plataforma.','Mover las rodillas para impulsar la carga.']
}];
function isCatalogId(id){return /^(tamadu-\d+|technogym-mg46)$/.test(id)}
function media(row){if(row.id==='technogym-mg46')return row.image===seatedCalfPhoto?seatedCalfPhoto:'';return /^tamadu-\d+$/.test(row.id)&&/^https:\/\/tamadu\.app\/exercise\/\d+\/[a-z0-9_]+\.webp$/i.test(row.image||'')?row.image:''}
function validate(rows){if(!Array.isArray(rows)||!rows.length)throw Error('Catálogo vacío');const ids=new Set(),names=new Set();for(const r of rows){if(!r.id||!r.name||!r.group||ids.has(r.id))throw Error('Ficha inválida o ID duplicado');const key=normalize(r.name)+'|'+normalize(r.equipment);ids.add(r.id);names.add(key)}return rows}
function match(ex,library){const rows=library.filter(r=>isCatalogId(r.id)&&r.isExcel&&!r.legacyOnly);for(const id of [ex.referenceExerciseId,ex.exerciseId,ex.id].filter(Boolean)){const found=rows.find(r=>r.id===id);if(found)return found}
const name=normalize(ex.catalogName||ex.name||ex.exerciseNameSnapshot);if(!name)return null;const matches=rows.filter(r=>r.id!=='technogym-mg46'&&[r.name,r.english,...(r.aliases||[])].some(n=>normalize(n)===name));const equipment=normalize(ex.equipment);const compatible=equipment?matches.filter(r=>normalize(r.equipment)===equipment):matches;return compatible.length===1?compatible[0]:null}
const searchCache=new WeakMap();function search(row,q){let hay=searchCache.get(row);if(hay===undefined){hay=normalize([row.name,row.english,row.group,row.equipment,row.pattern,row.variant,...(row.aliases||[]),...(row.primary||[]),...(row.secondary||[])].join(' '));searchCache.set(row,hay)}return normalize(q).split(' ').every(term=>hay.includes(term))}
function seriesImprovement(current,previous,unit,oldUnit){if(!current?.completed||!previous?.completed||!['kg','lb'].includes(unit)||unit!==oldUnit)return [];const normal=s=>!s.type||s.type==='normal';if(!normal(current)||!normal(previous)||Number(current.assistance||0)||Number(previous.assistance||0))return [];const valid=v=>v!==null&&v!==undefined&&v!==''&&Number.isFinite(Number(v));if(![current.weight,previous.weight,current.reps,previous.reps].every(valid))return [];const w=Number(current.weight)-Number(previous.weight),n=Number(current.reps)-Number(previous.reps);return [w>0&&n>=0?'+'+Number(w.toFixed(2))+' '+unit:null,n>0&&w>=0?'+'+n+' reps':null].filter(Boolean)}
function toApp(row){return {...row,subgroup:row.group,imageUrl:media(row),imageFinalUrl:media({...row,image:row.imageFinal}),referenceVideoUrl:'',pageUrl:row.id==='technogym-mg46'?pilot[0].pageUrl:'',imageReview:row.status,sourceWarning:row.mediaStatus,variant:'',isExcel:true,isCustom:false}}
function canonicalId(id,library){const r=library.find(x=>x.id===id);return r?.canonicalId||id}
// Exact links from the previous published catalogue; not user-supplied URLs.

function visual(row){return {image:media(row),end:media({...row,image:row.imageFinal}),demo:'',source:row.source||'',lyfta:''}}
root.GymCatalog=Object.freeze({pilot,isCatalogId,visual,normalize,validate,media,match,search,toApp,canonicalId,seriesImprovement});
})(typeof window==='undefined'?globalThis:window);
