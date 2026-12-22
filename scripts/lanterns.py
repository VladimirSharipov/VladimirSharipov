#!/usr/bin/env python3
"""Ночной обход: календарь коммитов, где Цапля зажигает фонари.
Запуск: python3 scripts/lanterns.py ЛОГИН assets/lanterns.svg   (только стандартная библиотека)"""
import json, math, os, random, re, sys, urllib.request
from datetime import date
W, H, P, C, X0, Y0, T = 1280, 350, 20.4, 16, 78, 122, 26
COL = ['#121622', '#8a4524', '#cf6229', '#f59a45', '#ffe2a8']

def fetch(user):
    q = urllib.request.Request(f'https://github.com/users/{user}/contributions', headers={'User-Agent': 'lanterns-calendar'})
    return urllib.request.urlopen(q, timeout=30).read().decode()

def parse(page):
    days = {}
    for tag in re.findall(r'<td[^>]*data-date=[^>]*>', page):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        days[a['id']] = [date.fromisoformat(a['data-date']), int(a['data-level']), 0]
    for i, txt in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)<', page):
        m = re.match(r'\s*([\d,]+) contribution', txt)
        if i in days and m: days[i][2] = int(m[1].replace(',', ''))
    out = sorted(days.values())
    if len(out) < 300: raise SystemExit(f'Календарь не разобран: найдено дней {len(out)}. Картинка не изменена.')
    return out

def n(v): return f'{v:.1f}'.rstrip('0').rstrip('.')

def build(days, art):
    r = random.Random(7); first = days[0][0]; off = (first.weekday() + 1) % 7
    cell = lambda d: divmod((d - first).days + off, 7)
    ctr = lambda d: (X0 + cell(d)[0] * P + C / 2, Y0 + cell(d)[1] * P + C / 2)
    lit = [d for d in days if d[1] > 0]
    glow = max(.4, 1 - len(lit) / 260)  # чем больше огней, тем мягче свечение каждого
    # маршрут: через каждый день с коммитами, на пустых участках — плавная волна
    stops = [(ctr(d[0]), d) for d in lit]; way = [((-70, 190), None)]
    for s in stops + [((1206, 206), None), ((1350, 176), None)]:
        (xa, ya), (xb, yb) = way[-1][0], s[0]; m = int((xb - xa) // 110)
        for i in range(1, m + 1):
            t = i / (m + 1); w = 34 * math.sin(math.pi * t) * (1 if (i + len(way)) % 2 else -1)
            way.append(((xa + (xb - xa) * t, min(238, max(134, ya + (yb - ya) * t + w))), None))
        way.append(s)
    pts, at = [way[0][0]], []; L = 0
    for i in range(len(way) - 1):
        a, b, c, e = (way[max(0, min(len(way) - 1, j))][0] for j in (i - 1, i, i + 1, i + 2))
        for s in range(1, 9):
            t = s / 8
            p = tuple(b[k] + (c[k] - b[k]) * (t * t * (3 - 2 * t) if k and abs(c[0] - b[0]) > 60 else t) for k in (0, 1))
            L += math.dist(p, pts[-1]); pts.append(p)
        if way[i + 1][1]: at.append((L, way[i + 1][1]))
    # фонарь в лапах висит ниже центра Цапли, поэтому путь поднят
    route = 'M' + 'L'.join(f'{n(x)} {n(y - 22)}' for x, y in pts)
    b = f'<rect width="{W}" height="{H}" fill="url(#s)"/><circle cx="1010" cy="70" r="150" fill="url(#mg)"/><circle cx="1010" cy="66" r="38" fill="#938c80"/><path d="M990 52h0M1022 80h0M1004 86h0M1030 56h0" stroke="#4f4c49" stroke-width="9" stroke-linecap="round" opacity=".5"/>'
    x = -5; d = f'M-5 {H}'; win = ''
    while x < W:
        w = r.uniform(34, 84); t = r.uniform(276, 322); d += f'L{n(x)} {n(t)}h{n(w * .4)}v-{n(r.choice([0, 0, 9, 16]))}h{n(w * .2)}V{n(t)}L{n(x + w)} {n(t)}'
        for _ in range(2):
            if r.random() < .3: win += f'M{n(x + r.uniform(6, w - 9))} {n(r.uniform(t + 8, 336))}h4v6h-4z'
        x += w
    b += f'<path d="{d}V{H}Z" fill="#0b0e16" stroke="#1d2333"/><path d="{win}" fill="#ffc27a" opacity=".6"/>'
    use = lambda s, x, y, e='': f'<g transform="translate({n(x)} {n(y)})" {e}>{s}</g>'
    b += use(art['title'], 58, 62) + use(art['sub'], 58 + art['title_w'] + 22, 60)
    def stat(key, val, x, y):
        s = use(art[key], x, y); x += art[key + '_w'] + 4
        for ch in str(val): s += use(art['digits'][ch][0], x, y); x += art['digits'][ch][1]
        return s
    b += stat('lit', sum(d[2] for d in days), 520, 60) + stat('days', len(lit), 710, 60)
    seen = None; lastx = -99
    for d in days:
        if d[0].month != seen:
            seen = d[0].month; x = X0 + cell(d[0])[0] * P
            if x - lastx > 40: b += use(art['months'][seen - 1], x, Y0 - 11); lastx = x
    for k, s in art['week'].items(): b += use(s, X0 - 10, Y0 + int(k) * P + 12)
    # пустые ночи — тёмные окна
    e = ''
    for d in days:
        if not d[1]: c, w = cell(d[0]); e += f'M{n(X0 + c * P + 2)} {n(Y0 + w * P)}h12q2 0 2 2v12q0 2-2 2h-12q-2 0-2-2v-12q0-2 2-2z'
    b += f'<path d="{e}" fill="{COL[0]}" fill-opacity=".9" stroke="#3b4666" stroke-width="1"/>'
    for l, d in at:
        x, y = ctr(d[0]); dl = f'style="animation-delay:{n(l / L * T - T)}s"'
        b += f'<g transform="translate({n(x)} {n(y)})"><circle r="{17 + 3 * d[1]}" fill="url(#lg)" opacity="{glow:.2f}" class="gl" {dl}/><circle r="9" fill="none" stroke="#ffc27a" stroke-width="1.6" class="ring" {dl}/><g class="lan" {dl}><path d="M-5-8H5L8-3V3L5 8H-5L-8 3V-3Z" fill="{COL[d[1]]}" stroke="#ece4d3" stroke-width="1"/><path d="M-7-3H7M-7 3H7" stroke="#0a0c12" stroke-width=".9" opacity=".6"/></g></g>'
    b += use(art['gate'], 1206, 206, '').replace(')"', ') scale(.86)"', 1)
    for i, (y, t, s) in enumerate(((108, 31, 1.15), (186, 38, 1.4), (258, 27, 1.05))):
        b += f'<g class="fly" style="animation-duration:{t}s;animation-delay:-{i * 11 + 6}s"><g transform="translate(0 {y}) scale({s})">{art["crow"]}</g></g>'
    b += f'<g class="heron" style="offset-path:path(\'{route}\')"><g transform="translate(-1 -9) scale(1.35)">{art["heron"]}</g></g>'
    rn = ''
    for _ in range(80):
        x, y, l = r.uniform(-60, W + 60), r.uniform(0, 350), r.uniform(14, 38)
        rn += f'M{n(x)} {n(y)}v{n(l)}M{n(x)} {n(y - 350)}v{n(l)}'
    b += f'<g transform="rotate(9 640 175)" opacity=".2"><path class="rn" d="{rn}" stroke="#ece4d3"/></g>'
    b += f'<rect x="14" y="14" width="{W - 28}" height="{H - 28}" fill="none" stroke="#ece4d3" stroke-width="2.5"/><rect x="21" y="21" width="{W - 42}" height="{H - 42}" fill="none" stroke="#ece4d3" stroke-width=".8"/>'
    css = f'''.heron{{offset-rotate:0deg;animation:go {T}s linear infinite}}@keyframes go{{from{{offset-distance:0%}}to{{offset-distance:100%}}}}
.wn,.wf{{transform-origin:0 -4px;animation:wn 1s ease-in-out infinite}}.wf{{animation-delay:-.12s}}@keyframes wn{{0%,100%{{transform:scaleY(1)}}50%{{transform:scaleY(-.55)}}}}
.wc{{transform-origin:0 -3px;animation:wn .7s ease-in-out infinite}}.fly{{animation:fly 30s linear infinite}}@keyframes fly{{from{{transform:translateX(1330px)}}to{{transform:translateX(-60px)}}}}
.lan{{animation:lan {T}s linear infinite}}@keyframes lan{{0%{{transform:scale(1.7)}}3%{{transform:scale(1)}}}}
.gl{{animation:gl {T}s linear infinite}}@keyframes gl{{0%{{opacity:1;transform:scale(2)}}5%{{opacity:{glow:.2f};transform:scale(1.15)}}60%{{opacity:{glow * .75:.2f}}}100%{{opacity:{glow * .4:.2f};transform:scale(.9)}}}}
.ring{{opacity:0;animation:ring {T}s linear infinite}}@keyframes ring{{0%{{opacity:1;transform:scale(.8)}}6%,100%{{opacity:0;transform:scale(4)}}}}
.rn{{animation:rn 1.1s linear infinite}}@keyframes rn{{to{{transform:translateY(350px)}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.fly{{display:none}}.heron{{offset-distance:40%}}}}'''
    defs = '''<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050609"/><stop offset="1" stop-color="#151a28"/></linearGradient><radialGradient id="mg"><stop offset=".2" stop-color="#c4321a" stop-opacity=".5"/><stop offset="1" stop-color="#c4321a" stop-opacity="0"/></radialGradient><radialGradient id="lg"><stop offset="0" stop-color="#ffc27a" stop-opacity=".7"/><stop offset="1" stop-color="#ffc27a" stop-opacity="0"/></radialGradient>'''
    t = 'Ночной обход: Цапля летит по календарю коммитов и зажигает фонари'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{t}"><title>{t}</title><style>{css}</style><defs>{defs}</defs>{b}</svg>\n'

if __name__ == '__main__':
    user, out = sys.argv[1:3]
    art = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lanterns_art.json'), encoding='utf-8'))
    days = parse(open(sys.argv[3], encoding='utf-8').read() if len(sys.argv) > 3 else fetch(user))
    s = build(days, art); open(out, 'w', encoding='utf-8').write(s)
    print(f'дней {len(days)}, с коммитами {sum(d[1] > 0 for d in days)}, всего {sum(d[2] for d in days)}, {len(s) // 1024} КБ')
