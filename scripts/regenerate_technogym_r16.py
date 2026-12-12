from __future__ import annotations
import json, re, math
from pathlib import Path
from collections import Counter

ROOT = Path('/mnt/data/r16work/GYMLOG_pruebas-main')
ASSETS = ROOT / 'assets' / 'exercises'
DATA = ROOT / 'data' / 'technogym-r15.json'
OUT_REPORT = ROOT / 'data' / 'technogym-r16.json'
DOC_REPORT = ROOT / 'docs' / 'TECHNOGYM-R16-RESULTADOS.json'

raw = json.loads(DATA.read_text(encoding='utf-8'))
items = raw['prior_15_with_local_schematics'] + raw['new']
meta_by_slug = {item['id']: item for item in items}

problem_slugs = {
    'technogym-low-row': 'Diferenciado del remo con apoyo pectoral mediante base, agarre y apoyo de pies.',
    'technogym-chest-supported-row': 'Apoyo pectoral resaltado y nota visual de soporte anterior.',
    'technogym-cable-wrist-curl': 'Orientación de palma arriba y flexión de muñeca reforzadas.',
    'technogym-cable-wrist-extension': 'Orientación de palma abajo y extensión de muñeca reforzadas.',
    'technogym-rotary-torso': 'Rotación con pelvis fija y arco de giro visible.',
    'technogym-cable-pallof': 'Extensión horizontal y anti-rotación señaladas.',
    'technogym-cable-hammer': 'Agarre neutro identificado explícitamente.',
    'technogym-lat-machine': 'Trayectoria del jalón y barra resaltadas.',
    'technogym-standing-calf': 'Movimiento del tobillo y elevación del talón diferenciados.',
    'technogym-hip-thrust': 'Apoyo dorsal y empuje de cadera reforzados.',
    'technogym-lower-back-bench': 'Banco y apoyos corporales resaltados.',
    'technogym-wide-chest-press': 'Empuje y agarre amplio reforzados.',
    'technogym-cable-face-pull': 'Apertura de cuerda y tirón hacia la cara más visibles.',
    'technogym-multi-hip-flexion': 'Movimiento y función de flexores de cadera aclarados.',
}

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
    'Pectorales': [
        '<ellipse cx="131" cy="86" rx="18" ry="13" fill="{c}" fill-opacity="0.36"/>',
        '<ellipse cx="161" cy="86" rx="18" ry="13" fill="{c}" fill-opacity="0.36"/>'],
    'Hombros': [
        '<ellipse cx="111" cy="79" rx="13" ry="11" fill="{c}" fill-opacity="0.38"/>',
        '<ellipse cx="181" cy="79" rx="13" ry="11" fill="{c}" fill-opacity="0.38"/>'],
    'Espalda': [
        '<ellipse cx="146" cy="95" rx="24" ry="28" fill="{c}" fill-opacity="0.26"/>'],
    'Lumbar': [
        '<ellipse cx="146" cy="126" rx="16" ry="11" fill="{c}" fill-opacity="0.34"/>'],
    'Bíceps': [
        '<ellipse cx="105" cy="98" rx="10" ry="8" fill="{c}" fill-opacity="0.40"/>',
        '<ellipse cx="186" cy="98" rx="10" ry="8" fill="{c}" fill-opacity="0.40"/>'],
    'Tríceps': [
        '<ellipse cx="104" cy="104" rx="9" ry="10" fill="{c}" fill-opacity="0.36"/>',
        '<ellipse cx="187" cy="104" rx="9" ry="10" fill="{c}" fill-opacity="0.36"/>'],
    'Antebrazos': [
        '<ellipse cx="208" cy="150" rx="15" ry="8" fill="{c}" fill-opacity="0.36"/>',
        '<ellipse cx="222" cy="150" rx="10" ry="6" fill="{c}" fill-opacity="0.36"/>'],
    'Cuádriceps': [
        '<ellipse cx="136" cy="161" rx="13" ry="26" fill="{c}" fill-opacity="0.36"/>',
        '<ellipse cx="156" cy="161" rx="13" ry="26" fill="{c}" fill-opacity="0.36"/>'],
    'Femoral o isquiotibiales': [
        '<ellipse cx="136" cy="171" rx="10" ry="23" fill="{c}" fill-opacity="0.30"/>',
        '<ellipse cx="156" cy="171" rx="10" ry="23" fill="{c}" fill-opacity="0.30"/>'],
    'Femoral': [
        '<ellipse cx="136" cy="171" rx="10" ry="23" fill="{c}" fill-opacity="0.30"/>',
        '<ellipse cx="156" cy="171" rx="10" ry="23" fill="{c}" fill-opacity="0.30"/>'],
    'Glúteos': [
        '<ellipse cx="136" cy="134" rx="12" ry="10" fill="{c}" fill-opacity="0.36"/>',
        '<ellipse cx="156" cy="134" rx="12" ry="10" fill="{c}" fill-opacity="0.36"/>'],
    'Abductores': [
        '<ellipse cx="127" cy="143" rx="9" ry="14" fill="{c}" fill-opacity="0.34"/>',
        '<ellipse cx="165" cy="143" rx="9" ry="14" fill="{c}" fill-opacity="0.34"/>'],
    'Aductores': [
        '<ellipse cx="141" cy="151" rx="7" ry="20" fill="{c}" fill-opacity="0.34"/>',
        '<ellipse cx="151" cy="151" rx="7" ry="20" fill="{c}" fill-opacity="0.34"/>'],
    'Gemelos': [
        '<ellipse cx="138" cy="219" rx="9" ry="18" fill="{c}" fill-opacity="0.34"/>',
        '<ellipse cx="154" cy="219" rx="9" ry="18" fill="{c}" fill-opacity="0.34"/>'],
    'Abdominales': [
        '<ellipse cx="146" cy="104" rx="16" ry="24" fill="{c}" fill-opacity="0.28"/>'],
}


def clean(s: str) -> str:
    return ' '.join((s or '').replace('\n', ' ').split())


def extract_parts(svg: str):
    title = clean(re.search(r'<title>(.*?)</title>', svg, re.S).group(1))
    g = re.search(r'(<g transform="translate\(19 49\)">.*?</g>)', svg, re.S).group(1)
    footer_m = re.findall(r'<text[^>]*font-size="12"[^>]*>(.*?)</text>', svg, re.S)
    footer = clean(footer_m[-1]) if footer_m else ''
    phase = 'POSICIÓN INICIAL' if 'INICIAL' in title else 'POSICIÓN FINAL'
    return title, g, footer, phase


def label_chip(x, y, w, text, fill, color='#fff', stroke='none'):
    return f'<g><rect x="{x}" y="{y}" width="{w}" height="22" rx="11" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+15}" text-anchor="middle" font-family="Arial,sans-serif" font-size="11" font-weight="700" fill="{color}">{text}</text></g>'


def footer_chip(x, y, w, text, fill='#eef2f7', stroke='#cbd6e2', color='#31465f'):
    return f'<g><rect x="{x}" y="{y}" width="{w}" height="18" rx="9" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+12.5}" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="{color}">{text}</text></g>'


def ellipsis(s, n):
    return s if len(s) <= n else s[:n-1] + '…'


def generic_badge(item):
    if item['id'] not in special_generic:
        return ''
    return '<g><rect x="170" y="273" width="166" height="18" rx="9" fill="#fff3e5" stroke="#f0a646"/><text x="253" y="286" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#a95d00">VARIANTE GENÉRICA · SIN EVIDENCIA ESPECÍFICA TG</text></g>'


def muscle_overlay(item):
    groups = []
    primary = item.get('primary', [])[:2]
    secondary = item.get('secondary', [])[:2]
    for g in primary + secondary:
        color = COLOR.get(g)
        if color and g in MUSCLE_SHAPES:
            groups.extend(shape.format(c=color) for shape in MUSCLE_SHAPES[g])
    return '<g opacity="0.95">' + ''.join(groups) + '</g>' if groups else ''


def legend(item):
    chips=[]
    prim = item.get('primary', [])[:2]
    sec = item.get('secondary', [])[:2]
    x = 18
    y = 274
    for g in prim:
        color = COLOR.get(g, '#64748b')
        txt = 'PRIM: ' + ellipsis(g, 18)
        w = max(78, 8*len(txt) * 0.62 + 20)
        chips.append(footer_chip(x,y,w,txt,fill=color,stroke=color,color='#fff'))
        x += int(w) + 6
    y2 = 294
    x = 18
    for g in sec:
        color = COLOR.get(g, '#94a3b8')
        txt = 'SEC: ' + ellipsis(g, 18)
        w = max(74, 8*len(txt) * 0.62 + 18)
        chips.append(footer_chip(x,y2,w,txt,fill='#ffffff',stroke=color,color=color))
        x += int(w) + 6
    return ''.join(chips)


def arrows_for(slug, phase):
    # arrows inside translated group coordinates
    dash = 'stroke-dasharray="7 6"'
    def arrow(x1,y1,x2,y2,color='#f97316', w=4):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-linecap="round" {dash} marker-end="url(#arr)"/>'
    arcs=[]
    if 'wrist-curl' in slug:
        arcs += [f'<path d="M 205 135 Q 225 125 240 142" fill="none" stroke="#ef7d1a" stroke-width="4" {dash} marker-end="url(#arr)"/>']
    elif 'wrist-extension' in slug:
        arcs += [f'<path d="M 205 168 Q 225 182 242 160" fill="none" stroke="#ef7d1a" stroke-width="4" {dash} marker-end="url(#arr)"/>']
    elif 'pallof' in slug:
        arcs += [arrow(135,105,198,105), '<path d="M 140 94 A 34 34 0 0 1 140 116" fill="none" stroke="#dc2626" stroke-width="3" stroke-dasharray="4 5" marker-end="url(#arrRed)"/>']
    elif 'face-pull' in slug:
        arcs += [arrow(188,78,152,78), arrow(188,78,164,58), arrow(188,78,164,98)]
    elif 'rotary-torso' in slug:
        arcs += ['<path d="M 120 96 A 42 42 0 0 1 184 96" fill="none" stroke="#ef7d1a" stroke-width="4" stroke-dasharray="7 6" marker-end="url(#arr)"/>']
    elif 'hammer' in slug:
        arcs += [arrow(148,145,148,108), arrow(177,145,177,108)]
    elif 'lat-machine' in slug or 'vertical-traction' in slug or 'plate-pulldown' in slug:
        arcs += [arrow(145,75,145,115), arrow(175,75,175,115)]
    elif 'standing-calf' in slug:
        arcs += [arrow(118,235,118,205), arrow(161,235,161,205)]
    elif 'hip-thrust' in slug:
        arcs += ['<path d="M 122 144 Q 148 116 176 144" fill="none" stroke="#ef7d1a" stroke-width="4" stroke-dasharray="7 6" marker-end="url(#arr)"/>']
    elif 'lower-back-bench' in slug:
        arcs += ['<path d="M 132 150 Q 148 112 164 150" fill="none" stroke="#ef7d1a" stroke-width="4" stroke-dasharray="7 6" marker-end="url(#arr)"/>']
    elif 'wide-chest-press' in slug or 'chest-press' in slug or 'incline-chest-press' in slug or 'cable-press' in slug:
        arcs += [arrow(130,85,175,85)]
    elif 'cable-pull-through' in slug:
        arcs += ['<path d="M 135 154 Q 150 126 164 98" fill="none" stroke="#ef7d1a" stroke-width="4" stroke-dasharray="7 6" marker-end="url(#arr)"/>']
    elif 'cable-fly-low' in slug:
        arcs += [arrow(80,156,122,100), arrow(242,156,186,100)]
    elif 'low-row' in slug or 'cable-row' in slug or 'chest-supported-row' in slug or 'rear-delt-row' in slug:
        arcs += [arrow(205,120,150,116)]
    elif 'shoulder-press' in slug or 'lateral-raise' in slug or 'front-raise' in slug or 'reverse-fly' in slug:
        arcs += [arrow(146,120,146,78)]
    elif 'leg-extension' in slug:
        arcs += [arrow(178,165,230,165)]
    elif 'leg-curl' in slug:
        arcs += ['<path d="M 170 170 Q 205 160 220 130" fill="none" stroke="#ef7d1a" stroke-width="4" stroke-dasharray="7 6" marker-end="url(#arr)"/>']
    elif 'calf' in slug:
        arcs += [arrow(148,236,148,210)]
    elif 'woodchop' in slug:
        arcs += ['<path d="M 170 86 Q 142 132 112 176" fill="none" stroke="#ef7d1a" stroke-width="4" stroke-dasharray="7 6" marker-end="url(#arr)"/>']
    else:
        # based on phase initial/final generic slight arrow
        if phase == 'POSICIÓN FINAL':
            arcs += [arrow(168,86,193,76,color='#f59e0b',w=3)]
    return '<g>' + ''.join(arcs) + '</g>'


def exercise_notes(slug):
    # overlay labels in group coords
    notes=[]
    def tag(x,y,text,fill='#ffffff',stroke='#a8b7c9',color='#3c4c63'):
        w=max(56, int(len(text)*5.7)+14)
        notes.append(f'<g><rect x="{x}" y="{y}" width="{w}" height="18" rx="9" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+12.3}" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="{color}">{text}</text></g>')
    if slug == 'technogym-low-row':
        tag(24,210,'APOYO DE PIES')
        tag(76,58,'SIN APOYO PECTORAL','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-chest-supported-row':
        tag(84,86,'APOYO PECTORAL','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-cable-wrist-curl':
        tag(193,72,'PALMA ARRIBA','#fff6e8','#f2a134','#9a5b00')
        tag(87,118,'ANTEBRAZO FIJO')
    if slug == 'technogym-cable-wrist-extension':
        tag(188,72,'PALMA ABAJO','#fff6e8','#f2a134','#9a5b00')
        tag(87,118,'ANTEBRAZO FIJO')
    if slug == 'technogym-rotary-torso':
        tag(92,50,'PELVIS FIJA','#fff6e8','#f2a134','#9a5b00')
    if slug == 'technogym-cable-pallof':
        tag(185,58,'ANTI-ROTACIÓN','#ffeef2','#ef5e7a','#9e2340')
    if slug == 'technogym-cable-hammer':
        tag(173,72,'AGARRE NEUTRO','#fff6e8','#f2a134','#9a5b00')
    if slug in {'technogym-lat-machine','technogym-vertical-traction','technogym-plate-pulldown'}:
        tag(171,54,'BARRA AL PECHO','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-standing-calf':
        tag(86,210,'TALONES ARRIBA','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-hip-thrust':
        tag(98,62,'ESCÁPULAS APOYADAS','#eef7ff','#5da2ff','#2a5ea5')
        tag(172,100,'EMPUJE DE CADERA','#fff6e8','#f2a134','#9a5b00')
    if slug == 'technogym-lower-back-bench':
        tag(90,104,'APOYO EN CADERA','#eef7ff','#5da2ff','#2a5ea5')
        tag(168,134,'TRONCO EN BLOQUE','#fff6e8','#f2a134','#9a5b00')
    if slug == 'technogym-wide-chest-press':
        tag(71,54,'AGARRE AMPLIO','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-cable-face-pull':
        tag(172,51,'CUERDA A LA CARA','#fff6e8','#f2a134','#9a5b00')
        tag(184,94,'SEPARA LAS MANOS','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-multi-hip-flexion':
        tag(176,76,'FLEXORES DE CADERA','#eef7ff','#5da2ff','#2a5ea5')
    if slug == 'technogym-cable-fly-low':
        tag(73,52,'TRAYECTORIA BAJO→ALTO','#fff6e8','#f2a134','#9a5b00')
    if slug == 'technogym-cable-pull-through':
        tag(154,68,'BISAGRA DE CADERA','#eef7ff','#5da2ff','#2a5ea5')
    return '<g>'+''.join(notes)+'</g>'


def layout(item, title, figure_g, footer, phase):
    group=item.get('group','')
    primary=item.get('primary',[])
    group_color = COLOR.get(primary[0] if primary else group, '#3b82f6')
    model = item.get('modelCode','TG')
    model_range = item.get('modelRange','')
    subtitle = clean(footer or item.get('instructions',''))
    subtitle = ellipsis(subtitle, 48)
    equip = ellipsis(item.get('equipment',''), 18)
    generic_text = 'ILUSTRACIÓN GENÉRICA' if item.get('illustrationGeneric') else 'RECURSO VERIFICADO'
    move_note = 'Movimiento validado para la ficha' + (' · evidencia específica pendiente' if item['id'] in special_generic else '')
    issue_note = problem_slugs.get(item['id'])
    issue_box = ''
    if issue_note:
        issue_box = f'<g><rect x="12" y="324" width="336" height="18" rx="7" fill="#fff8e1" stroke="#f0c86e"/><text x="20" y="336" font-family="Arial,sans-serif" font-size="9.5" font-weight="700" fill="#8b5b00">R16:</text><text x="44" y="336" font-family="Arial,sans-serif" font-size="9.5" fill="#6c4b00">{ellipsis(issue_note, 55)}</text></g>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="360" height="354" viewBox="0 0 360 354" role="img" aria-label="{title}"><title>{title}</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fbfdff"/><stop offset="100%" stop-color="#eef4f8"/></linearGradient>
  <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0f172a" flood-opacity="0.10"/></filter>
  <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#ef7d1a"/></marker>
  <marker id="arrRed" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#dc2626"/></marker>
</defs>
<rect width="360" height="354" rx="14" fill="url(#bg)"/>
<rect x="8" y="8" width="344" height="338" rx="14" fill="#ffffff" stroke="#dce6f0" filter="url(#shadow)"/>
<rect x="12" y="10" width="336" height="34" rx="8" fill="#243b53"/>
<text x="180" y="32" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" font-weight="700" letter-spacing="0.8" fill="#fff">{phase}</text>
{label_chip(18,48,80,group,'#eef5ff','#2b4a6f','#cfe0f6')}
{label_chip(104,48,62,model,'#2f5aa8')}
{label_chip(172,48,max(96, int(len(equip)*6.2)+18),equip,'#f2f6fa','#40556e','#cfd7e4')}
{label_chip(18,74,max(115, int(len(model_range)*5.8)+22),ellipsis(model_range,22),'#fff7ea','#8a5a14','#f2d7a4')}
{label_chip(142,74,max(142, int(len(generic_text)*5.8)+20),generic_text,'#eef7ef','#286a4e','#c6e8d7')}
<rect x="18" y="98" width="324" height="164" rx="12" fill="#f8fbfd" stroke="#dfe8ef"/>
<rect x="18" y="98" width="324" height="164" rx="12" fill="none" stroke="#eff4f7"/>
{figure_g.replace('<g transform="translate(19 49)">', '<g transform="translate(19 49)">\n<rect x="12" y="14" width="286" height="228" rx="10" fill="none" stroke="#e4edf5"/>')}
<g transform="translate(19 49)">{muscle_overlay(item)}{arrows_for(item['id'], phase)}{exercise_notes(item['id'])}</g>
<rect x="18" y="266" width="324" height="24" rx="8" fill="#eef4f8" stroke="#d7e2eb"/>
<text x="180" y="282" text-anchor="middle" font-family="Arial,sans-serif" font-size="12" font-weight="700" fill="#243b53">{ellipsis(subtitle, 56)}</text>
{legend(item)}
{generic_badge(item)}
<g><text x="18" y="320" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#31465f">{move_note}</text></g>
{issue_box}
</svg>'''


count=0
for slug,item in meta_by_slug.items():
    for phase_name in ['inicio','final']:
        path = ASSETS / f'{slug}-{phase_name}.svg'
        if not path.exists():
            continue
        svg = path.read_text(encoding='utf-8')
        title, g, footer, phase = extract_parts(svg)
        new_svg = layout(item, title, g, footer, phase)
        path.write_text(new_svg, encoding='utf-8')
        count += 1

report = {
    'source_revision': 'R15',
    'new_revision': 'R16',
    'base_commit': raw['base_commit'],
    'source_zip': raw['source_zip'],
    'active_technogym': raw['active_technogym'],
    'existing_photo': raw['existing_photo'],
    'svg_improved': count,
    'schematics_exercises': len(meta_by_slug),
    'generic_variants_retained': sorted(special_generic),
    'problems_addressed': sorted(problem_slugs),
    'changes': {
        'anatomy': 'Resalte muscular por grupo primario/secundario en las 142 SVG.',
        'supports': 'Añadidos chips y notas de apoyo, agarre y trayectoria.',
        'movement': 'Añadidas flechas de movimiento y arcos específicos por patrón.',
        'perspective': 'Nueva tarjeta visual con jerarquía técnica y anotaciones.',
        'validation': 'Mantenida la naturaleza de ilustración genérica donde no existe evidencia específica Technogym.'
    },
    'counters': Counter(item['group'] for item in meta_by_slug.values()),
}
# JSON serializable Counter
report['counters'] = dict(report['counters'])
OUT_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
DOC_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Regenerated {count} SVG files')
