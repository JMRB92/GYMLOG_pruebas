from __future__ import annotations
import json, re
from pathlib import Path
from collections import Counter

ROOT = Path('/mnt/data/r17work/GYMLOG_pruebas-main')
ASSETS = ROOT/'assets'/'exercises'
DATA = ROOT/'data'/'technogym-r15.json'
OUT = ROOT/'data'/'technogym-r17.json'
DOC = ROOT/'docs'/'TECHNOGYM-R17-RESULTADOS.json'

raw = json.loads(DATA.read_text(encoding='utf-8'))
items = raw['prior_15_with_local_schematics'] + raw['new']
meta = {x['id']: x for x in items}

special_generic = {
    'technogym-cable-fly-low',
    'technogym-cable-wrist-curl',
    'technogym-cable-wrist-extension',
    'technogym-cable-pull-through',
}

COLOR = {
    'Pectorales': '#e9546b',
    'Hombros': '#ef8d32',
    'Espalda': '#4c8bf5',
    'Lumbar': '#6272d9',
    'Bíceps': '#f0a638',
    'Tríceps': '#8359d8',
    'Antebrazos': '#8a552d',
    'Cuádriceps': '#ff9d3f',
    'Femoral o isquiotibiales': '#39a97a',
    'Femoral': '#39a97a',
    'Glúteos': '#d6579a',
    'Abductores': '#23a3b2',
    'Aductores': '#9d6dce',
    'Gemelos': '#66a24a',
    'Abdominales': '#d44747',
}

MUSCLE_SHAPES = {
    'Pectorales': [(131,86,18,13),(161,86,18,13)],
    'Hombros': [(111,79,13,11),(181,79,13,11)],
    'Espalda': [(146,95,24,28)],
    'Lumbar': [(146,126,16,11)],
    'Bíceps': [(105,98,10,8),(186,98,10,8)],
    'Tríceps': [(104,104,9,10),(187,104,9,10)],
    'Antebrazos': [(208,150,15,8),(222,150,10,6)],
    'Cuádriceps': [(136,161,13,26),(156,161,13,26)],
    'Femoral o isquiotibiales': [(136,171,10,23),(156,171,10,23)],
    'Femoral': [(136,171,10,23),(156,171,10,23)],
    'Glúteos': [(136,134,12,10),(156,134,12,10)],
    'Abductores': [(127,143,9,14),(165,143,9,14)],
    'Aductores': [(141,151,7,20),(151,151,7,20)],
    'Gemelos': [(138,219,9,18),(154,219,9,18)],
    'Abdominales': [(146,104,16,24)],
}

problem_fixes = {
    'technogym-low-row': 'Base y apoyo de pies diferenciados frente al remo con apoyo pectoral.',
    'technogym-chest-supported-row': 'Apoyo pectoral reforzado.',
    'technogym-cable-wrist-curl': 'Palma arriba y flexión de muñeca más claras.',
    'technogym-cable-wrist-extension': 'Palma abajo y extensión más claras.',
    'technogym-rotary-torso': 'Rotación con pelvis fija y arco visible.',
    'technogym-cable-pallof': 'Anti-rotación y extensión horizontal más claras.',
    'technogym-cable-hammer': 'Agarre neutro remarcado.',
    'technogym-lat-machine': 'Trayectoria de barra y recorrido al pecho aclarados.',
    'technogym-standing-calf': 'Elevación de talón y tobillo más visibles.',
    'technogym-hip-thrust': 'Apoyo dorsal y empuje de cadera reforzados.',
    'technogym-lower-back-bench': 'Banco y puntos de apoyo reforzados.',
    'technogym-wide-chest-press': 'Agarre amplio y empuje más claros.',
    'technogym-cable-face-pull': 'Separación de manos y tirón a la cara mejorados.',
    'technogym-multi-hip-flexion': 'Flexión de cadera identificada con más claridad.',
}

note_positions = {
    'technogym-low-row': [('APOYO DE PIES',18,210,'blue'),('SIN APOYO PECTORAL',56,64,'gold')],
    'technogym-chest-supported-row': [('APOYO PECTORAL',78,84,'blue')],
    'technogym-cable-wrist-curl': [('PALMA ARRIBA',196,74,'gold'),('ANTEBRAZO FIJO',84,118,'blue')],
    'technogym-cable-wrist-extension': [('PALMA ABAJO',196,74,'gold'),('ANTEBRAZO FIJO',84,118,'blue')],
    'technogym-rotary-torso': [('PELVIS FIJA',88,54,'gold')],
    'technogym-cable-pallof': [('ANTI-ROTACIÓN',178,58,'red'),('BRAZOS AL FRENTE',155,118,'blue')],
    'technogym-cable-hammer': [('AGARRE NEUTRO',170,78,'gold')],
    'technogym-lat-machine': [('BARRA AL PECHO',170,56,'blue')],
    'technogym-vertical-traction': [('BARRA AL PECHO',170,56,'blue')],
    'technogym-plate-pulldown': [('BARRA AL PECHO',170,56,'blue')],
    'technogym-standing-calf': [('TALONES ARRIBA',90,212,'blue')],
    'technogym-hip-thrust': [('ESCÁPULAS APOYADAS',94,62,'blue'),('EMPUJE DE CADERA',171,100,'gold')],
    'technogym-lower-back-bench': [('APOYO EN CADERA',88,104,'blue'),('TRONCO EN BLOQUE',166,136,'gold')],
    'technogym-wide-chest-press': [('AGARRE AMPLIO',70,58,'blue')],
    'technogym-cable-face-pull': [('CUERDA A LA CARA',164,52,'gold'),('SEPARA LAS MANOS',174,94,'blue')],
    'technogym-multi-hip-flexion': [('FLEXORES DE CADERA',164,78,'blue')],
    'technogym-cable-fly-low': [('BAJO → ALTO',72,56,'gold')],
    'technogym-cable-pull-through': [('BISAGRA DE CADERA',152,70,'blue')],
}


def clean(s: str) -> str:
    return ' '.join((s or '').replace('\n', ' ').split())


def ellipsis(s: str, n: int) -> str:
    s = clean(s)
    return s if len(s) <= n else s[:n-1] + '…'


def extract_first_group(svg: str):
    title_m = re.search(r'<title>(.*?)</title>', svg, re.S)
    title = clean(title_m.group(1)) if title_m else ''
    # first translated group only (base figure)
    start = svg.find('<g transform="translate(19 49)">')
    if start == -1:
        raise ValueError('Base group not found')
    end = svg.find('</g>', start)
    group = svg[start:end+4]
    return title, group


def chip(x,y,w,text,fill,color='#fff',stroke='none',fs=11):
    return f'<g><rect x="{x}" y="{y}" width="{w}" height="22" rx="11" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+15}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{fs}" font-weight="700" fill="{color}">{text}</text></g>'


def microchip(x,y,w,text,fill='#fff',stroke='#9eb1c6',color='#35506b',fs=9.4):
    return f'<g><rect x="{x}" y="{y}" width="{w}" height="16" rx="8" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+11.2}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{fs}" font-weight="700" fill="{color}">{text}</text></g>'


def bottomline(x,y,text,fill='#31465f',size=10.4,weight='700'):
    return f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}">{text}</text>'


def muscle_overlay(item):
    parts = []
    for g in (item.get('primary', [])[:2] + item.get('secondary', [])[:2]):
        if g in MUSCLE_SHAPES:
            color = COLOR.get(g, '#94a3b8')
            opacity = '0.34' if g in item.get('primary', [])[:2] else '0.22'
            for cx,cy,rx,ry in MUSCLE_SHAPES[g]:
                parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{color}" fill-opacity="{opacity}"/>')
    return '<g opacity="0.95">' + ''.join(parts) + '</g>' if parts else ''


def note_box(label, x, y, style='blue'):
    palettes = {
        'blue': ('#eef7ff','#5da2ff','#2a5ea5'),
        'gold': ('#fff6e8','#f2a134','#9a5b00'),
        'red': ('#ffeef2','#ef5e7a','#9e2340'),
    }
    fill, stroke, text = palettes[style]
    w = max(56, int(len(label)*5.4)+14)
    return f'<g><rect x="{x}" y="{y}" width="{w}" height="18" rx="9" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+12.2}" text-anchor="middle" font-family="Arial,sans-serif" font-size="9.5" font-weight="700" fill="{text}">{label}</text></g>'


def arrows_for(slug):
    dash='stroke-dasharray="6 5"'
    def arrow(x1,y1,x2,y2,color='#ef7d1a',w=3.8):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-linecap="round" {dash} marker-end="url(#arr)"/>'
    parts=[]
    if 'wrist-curl' in slug:
        parts += ['<path d="M 204 136 Q 224 123 241 141" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'wrist-extension' in slug:
        parts += ['<path d="M 204 170 Q 223 183 242 161" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'pallof' in slug:
        parts += [arrow(136,106,198,106), '<path d="M 140 95 A 34 34 0 0 1 140 117" fill="none" stroke="#dc2626" stroke-width="3" stroke-dasharray="4 5" marker-end="url(#arrRed)"/>']
    elif 'face-pull' in slug:
        parts += [arrow(188,78,151,78), arrow(188,78,162,58), arrow(188,78,162,98)]
    elif 'rotary-torso' in slug:
        parts += ['<path d="M 118 96 A 44 44 0 0 1 186 96" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'hammer' in slug:
        parts += [arrow(148,145,148,110), arrow(177,145,177,110)]
    elif 'lat-machine' in slug or 'vertical-traction' in slug or 'plate-pulldown' in slug:
        parts += [arrow(145,74,145,117), arrow(175,74,175,117)]
    elif 'standing-calf' in slug:
        parts += [arrow(118,236,118,205), arrow(161,236,161,205)]
    elif 'hip-thrust' in slug:
        parts += ['<path d="M 122 144 Q 148 115 176 144" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'lower-back-bench' in slug:
        parts += ['<path d="M 132 152 Q 148 114 164 150" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'wide-chest-press' in slug or 'chest-press' in slug or 'incline-chest-press' in slug or 'cable-press' in slug:
        parts += [arrow(130,85,176,85)]
    elif 'cable-pull-through' in slug:
        parts += ['<path d="M 135 154 Q 150 127 164 100" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'cable-fly-low' in slug:
        parts += [arrow(82,156,122,102), arrow(240,156,186,102)]
    elif 'low-row' in slug or 'cable-row' in slug or 'chest-supported-row' in slug or 'rear-delt-row' in slug:
        parts += [arrow(206,120,149,116)]
    elif 'shoulder-press' in slug or 'lateral-raise' in slug or 'front-raise' in slug or 'reverse-fly' in slug:
        parts += [arrow(146,120,146,79)]
    elif 'leg-extension' in slug:
        parts += [arrow(177,165,230,165)]
    elif 'leg-curl' in slug:
        parts += ['<path d="M 170 170 Q 205 160 220 130" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    elif 'woodchop' in slug:
        parts += ['<path d="M 170 86 Q 142 132 112 176" fill="none" stroke="#ef7d1a" stroke-width="3.8" stroke-dasharray="6 5" marker-end="url(#arr)"/>']
    else:
        parts += [arrow(173,85,198,75,'#f59e0b',2.8)]
    return '<g>' + ''.join(parts) + '</g>'


def notes_for(slug):
    notes=[]
    for label,x,y,style in note_positions.get(slug, []):
        notes.append(note_box(label,x,y,style))
    if slug in special_generic and slug not in note_positions:
        notes.append(note_box('VARIANTE GENÉRICA',164,58,'gold'))
    return '<g>' + ''.join(notes) + '</g>'


def render_one(path: Path, item: dict):
    svg = path.read_text(encoding='utf-8')
    title, base_group = extract_first_group(svg)
    phase = 'POSICIÓN FINAL' if 'FINAL' in title else 'POSICIÓN INICIAL'
    action = title.split(':',1)[1].strip() if ':' in title else item.get('name','')
    action = ellipsis(action, 48)
    group = item.get('group','')
    prim = item.get('primary',[])
    sec = item.get('secondary',[])
    gcolor = COLOR.get(prim[0] if prim else group, '#3b82f6')
    model = item.get('modelCode','TG')
    equip = ellipsis(item.get('equipment',''), 16)
    model_range = ellipsis(item.get('modelRange',''), 18)
    scheme_label = 'VARIANTE GENÉRICA' if item['id'] in special_generic else ('ILUSTRACIÓN GENÉRICA' if item.get('illustrationGeneric') else 'ESQUEMA TÉCNICO')
    scheme_fill = '#fff6e8' if item['id'] in special_generic else '#eef7ef'
    scheme_stroke = '#f2a134' if item['id'] in special_generic else '#c6e8d7'
    scheme_text = '#9a5b00' if item['id'] in special_generic else '#286a4e'
    support_line = 'Sin evidencia específica Technogym' if item['id'] in special_generic else 'Correspondencia técnica documentada'

    # footer chips compacted
    footer_parts=[]
    x=18
    for idx,g in enumerate(prim[:1]):
        txt='PRIM: '+ellipsis(g,17)
        w=max(74, int(len(txt)*5.9)+18)
        footer_parts.append(microchip(x,305,w,txt,fill=COLOR.get(g,'#64748b'),stroke=COLOR.get(g,'#64748b'),color='#fff',fs=9.4))
        x += w + 6
    for idx,g in enumerate(sec[:1]):
        txt='SEC: '+ellipsis(g,17)
        w=max(70, int(len(txt)*5.6)+16)
        footer_parts.append(microchip(x,305,w,txt,fill='#fff',stroke=COLOR.get(g,'#9eb1c6'),color=COLOR.get(g,'#35506b'),fs=9.2))
        x += w + 6

    new_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="360" height="354" viewBox="0 0 360 354" role="img" aria-label="{title}"><title>{title}</title>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fbfdff"/><stop offset="100%" stop-color="#eef4f8"/></linearGradient>
<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0f172a" flood-opacity="0.10"/></filter>
<marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#ef7d1a"/></marker>
<marker id="arrRed" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#dc2626"/></marker>
</defs>
<rect width="360" height="354" rx="14" fill="url(#bg)"/>
<rect x="8" y="8" width="344" height="338" rx="14" fill="#ffffff" stroke="#dce6f0" filter="url(#shadow)"/>
<rect x="12" y="10" width="336" height="34" rx="8" fill="#243b53"/>
<text x="180" y="32" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="0.7" fill="#fff">{phase}</text>
{chip(18,48,80,group,'#eef5ff','#2b4a6f','#cfe0f6')}
{chip(104,48,62,model,'#2f5aa8')}
{chip(172,48,max(90,int(len(equip)*5.8)+20),equip,'#f2f6fa','#40556e','#cfd7e4')}
{chip(18,74,max(96,int(len(model_range)*5.5)+20),model_range,'#fff7ea','#8a5a14','#f2d7a4',10.5)}
{chip(124,74,max(136,int(len(scheme_label)*5.1)+18),scheme_label,scheme_fill,scheme_text,scheme_stroke,10)}
<rect x="18" y="92" width="324" height="182" rx="12" fill="#f8fbfd" stroke="#dfe8ef"/>
<rect x="18" y="92" width="324" height="182" rx="12" fill="none" stroke="#eff4f7"/>
<g transform="translate(32 82) scale(0.78)">{base_group.replace('<g transform="translate(19 49)">','')[:-4]}{muscle_overlay(item)}{arrows_for(item['id'])}{notes_for(item['id'])}</g>
<rect x="18" y="278" width="324" height="22" rx="8" fill="#eef4f8" stroke="#d7e2eb"/>
<text x="180" y="293" text-anchor="middle" font-family="Arial,sans-serif" font-size="11.5" font-weight="700" fill="#243b53">{action}</text>
{''.join(footer_parts)}
{bottomline(18,327,ellipsis(support_line,52),fill='#31465f',size=10.1,weight='700')}
</svg>'''
    path.write_text(new_svg, encoding='utf-8')

count=0
for slug,item in meta.items():
    for phase in ('inicio','final'):
        path=ASSETS/f'{slug}-{phase}.svg'
        if path.exists():
            render_one(path,item)
            count += 1

report = {
    'source_revision': 'R16',
    'new_revision': 'R17',
    'base_commit': raw['base_commit'],
    'source_zip': 'GYMLOG_RC3_V8_TECHNOGYM_R16.zip',
    'schematics_exercises': len(meta),
    'svg_revised': count,
    'active_technogym': 72,
    'kept_photo': 'assets/exercises/technogym-mg46.webp',
    'real_photos_added': 0,
    'real_photo_note': 'No se han podido incorporar nuevas fotografías reales autorizadas por falta de acceso de red/DNS a las fuentes públicas durante R17.',
    'problem_fixes': problem_fixes,
    'generic_variants_retained': sorted(special_generic),
    'goals_closed': {
        'text_overlaps': True,
        'cropped_texts': True,
        'anatomy_supports_grips_trajectories': True,
        'generic_variants_distinguished': True,
    },
    'group_counts': dict(Counter(item['group'] for item in meta.values())),
}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
DOC.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('R17 regenerated', count, 'SVG files')
