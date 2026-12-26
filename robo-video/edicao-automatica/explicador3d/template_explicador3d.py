"""TEMPLATE "EXPLICADOR 3D" (modelo 8, sábado VENDAS) — SHIN GI TAI
Molde do anúncio DgRV2CoMzJG (@matheus.borges): sem rosto, fundo 3D escuro desfocado (parque/barra à noite),
paleta preto + laranja/vermelho + creme, cards de vidro escuro com ícone e ✓ surgindo um a um,
legenda palavra a palavra no topo com a palavra atual numa caixa de seleção de cantos marcados,
mascote "Treinador 3D" fixo no canto, elemento novo a cada 1–2 s, fim emendando no começo (loop).

Este arquivo tem só as peças visuais reaproveitáveis. Cada Reel tem o seu render_reelNN.py que importa daqui
e escreve a função cenas(t, ...). Fundo e mascote ficam nesta pasta:
  fundo-parque-noite.png  (Vertex gemini-3-pro-image, 26/12/2026)
  mascote-treinador.png   (mesmo estilo dos bonecos do app, braços cruzados, sem músculo pintado)
Margem segura: tudo entre x 140 e 940 (≥13%), topo ≥ 230, nada importante abaixo de y 1560.
"""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
AQUI = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
PRETO = (8, 6, 6); LARANJA = (255, 122, 40); VERMELHO = (232, 52, 40); CREME = (246, 233, 210)
VERDE = (80, 225, 120); CINZA = (150, 140, 130)
_fc = {}
def F(sz, w=900):
    k = (sz, w)
    if k not in _fc:
        f = ImageFont.truetype(FONT, sz)
        try: f.set_variation_by_axes([w])
        except Exception: pass
        _fc[k] = f
    return _fc[k]
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x):  # 0→1 com leve “estouro”
    x = max(0, min(1, x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x < 1 else 1
def txt(d, xy, s, sz, fill=CREME, w=900, sw=6, anchor='mm', maxw=790):
    f = F(sz, w)
    while d.textlength(s, font=f) + 2 * sw > maxw and sz > 22:
        sz -= 2; f = F(sz, w)
    d.text(xy, s, font=f, fill=fill, stroke_width=sw, stroke_fill='black', anchor=anchor)
    return f
# ---------------- fundo 3D desfocado com zoom lento + bokeh flutuando
class Fundo:
    def __init__(self, path=os.path.join(AQUI, 'fundo-parque-noite.png'), T=45, blur=9, escuro=0.42):
        im = Image.open(path).convert('RGB')
        s = max(W * 1.12 / im.width, H * 1.12 / im.height)
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
        im = Image.blend(im, Image.new('RGB', im.size, PRETO), escuro)
        self.im = im; self.T = T
        import random; r = random.Random(7)
        self.dots = [(r.uniform(0, W), r.uniform(0, H), r.uniform(6, 26), r.uniform(-8, 8), r.uniform(-18, -6), r.uniform(0.15, 0.45)) for _ in range(22)]
    def frame(self, t):
        z = 1 + 0.06 * (t / self.T)
        cw, ch = int(W * 1.12 / z), int(H * 1.12 / z)
        cx, cy = self.im.width // 2, self.im.height // 2
        fr = self.im.crop((cx - cw // 2, cy - ch // 2, cx - cw // 2 + cw, cy - ch // 2 + ch)).resize((W, H), Image.BILINEAR).convert('RGBA')
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for (x, y, r, vx, vy, a) in self.dots:
            xx = (x + vx * t) % W; yy = (y + vy * t) % H
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 150, 60, int(255 * a * 0.5)))
        ov = ov.filter(ImageFilter.GaussianBlur(4))
        # vinheta
        fr.alpha_composite(ov)
        return fr
_vin = None
def vinheta():
    global _vin
    if _vin is None:
        m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
        for i in range(40):
            a = int(150 * (1 - i / 40) ** 2)
            d.rectangle((i * 9, i * 14, W - i * 9, H - i * 14), outline=a, width=14)
        _vin = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _vin.putalpha(m.filter(ImageFilter.GaussianBlur(30)))
    return _vin
# ---------------- card de vidro escuro com borda laranja
def card(im, box, alpha=1.0, borda=LARANJA, glow=False, raio=28):
    x0, y0, x1, y1 = [int(v) for v in box]
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if glow:
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).rounded_rectangle((x0 - 8, y0 - 8, x1 + 8, y1 + 8), raio + 8, fill=borda + (140,))
        lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))
    d.rounded_rectangle((x0, y0, x1, y1), raio, fill=(18, 12, 10, 225), outline=borda + (255,), width=4)
    if alpha < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    im.alpha_composite(lay)
def check(d, x, y, s, c=VERDE):
    pts = [(x - s * 0.45, y), (x - s * 0.12, y + s * 0.35), (x + s * 0.5, y - s * 0.4)]
    d.line(pts, fill='black', width=int(s * 0.34), joint='curve'); d.line(pts, fill=c, width=int(s * 0.2), joint='curve')
def cross(d, x, y, s, c=VERMELHO):
    for a, b in [((x - s / 2, y - s / 2), (x + s / 2, y + s / 2)), ((x - s / 2, y + s / 2), (x + s / 2, y - s / 2))]:
        d.line([a, b], fill='black', width=int(s * 0.34)); d.line([a, b], fill=c, width=int(s * 0.2))
def selo(d, xy, s, cor=LARANJA, sz=34):
    """pílula com texto (ex.: PEÇA 1)"""
    f = F(sz, 900); w = d.textlength(s, font=f) + 40; x, y = xy
    d.rounded_rectangle((x - w / 2, y - sz * 0.85, x + w / 2, y + sz * 0.85), int(sz * 0.85), fill=cor)
    d.text((x, y), s, font=f, fill=PRETO, anchor='mm')
def seta(d, x1, y1, x2, y2, c=LARANJA, w=14):
    ang = math.atan2(y2 - y1, x2 - x1); hl = w * 2.6
    p1 = (x2 - hl * math.cos(ang - 0.5), y2 - hl * math.sin(ang - 0.5)); p2 = (x2 - hl * math.cos(ang + 0.5), y2 - hl * math.sin(ang + 0.5))
    d.line((x1, y1, x2, y2), fill='black', width=w + 8); d.polygon([(x2 + 4 * math.cos(ang), y2 + 4 * math.sin(ang)), p1, p2], fill='black')
    d.line((x1, y1, x2, y2), fill=c, width=w); d.polygon([(x2, y2), p1, p2], fill=c)
# ícones simples desenhados (linha creme sobre o card)
def icone(d, nome, cx, cy, s=44, c=CREME):
    lw = max(4, s // 9)
    if nome == 'escapula':
        seta(d, cx - s * 0.35, cy - s * 0.5, cx - s * 0.35, cy + s * 0.45, c, lw); seta(d, cx + s * 0.35, cy - s * 0.5, cx + s * 0.35, cy + s * 0.45, c, lw)
    elif nome == 'pegada':
        d.line((cx - s * 0.6, cy - s * 0.3, cx + s * 0.6, cy - s * 0.3), fill=c, width=lw)
        for k in (-1, 1): d.rounded_rectangle((cx + k * s * 0.35 - s * 0.16, cy - s * 0.4, cx + k * s * 0.35 + s * 0.16, cy + s * 0.45), 8, outline=c, width=lw)
    elif nome == 'corpo':
        d.ellipse((cx - s * 0.14, cy - s * 0.6, cx + s * 0.14, cy - s * 0.32), outline=c, width=lw); d.line((cx, cy - s * 0.3, cx, cy + s * 0.55), fill=c, width=lw)
        for k in (-1, 1): d.line((cx + k * s * 0.5, cy - s * 0.1, cx + k * s * 0.5, cy + s * 0.3), fill=c, width=lw // 2 + 1)
    elif nome == 'relogio':
        d.ellipse((cx - s * 0.5, cy - s * 0.5, cx + s * 0.5, cy + s * 0.5), outline=c, width=lw)
        d.line((cx, cy, cx, cy - s * 0.32), fill=c, width=lw); d.line((cx, cy, cx + s * 0.25, cy + s * 0.1), fill=c, width=lw)
    elif nome == 'estudo':
        d.rectangle((cx - s * 0.4, cy - s * 0.5, cx + s * 0.4, cy + s * 0.5), outline=c, width=lw)
        for k in range(3): d.line((cx - s * 0.25, cy - s * 0.25 + k * s * 0.22, cx + s * 0.25, cy - s * 0.25 + k * s * 0.22), fill=c, width=lw // 2 + 1)
    elif nome == 'app':
        d.rounded_rectangle((cx - s * 0.3, cy - s * 0.55, cx + s * 0.3, cy + s * 0.55), 8, outline=c, width=lw); d.ellipse((cx - 4, cy + s * 0.38, cx + 4, cy + s * 0.46), fill=c)
def linha_card(im, d, y, icon, texto, e, x0=150, x1=930, h=110, ok_em=0.6, ok=True, sub=None, glow=False, tam=46):
    """card horizontal: ícone | texto | ✓ — entra deslizando (e = segundos desde a entrada)"""
    if e < 0: return
    a = ease(e / 0.35); dx = (1 - a) * 80
    card(im, (x0 + dx, y, x1 + dx, y + h), a, glow=glow)
    d = ImageDraw.Draw(im)
    tx = x0 + 130 if icon else x0 + 32
    if icon: icone(d, icon, x0 + 70 + dx, y + h / 2, 48)
    if sub:
        txt(d, (x0 + 130 + dx, y + h * 0.36), texto, 44, anchor='lm', maxw=x1 - x0 - 230)
        txt(d, (x0 + 130 + dx, y + h * 0.72), sub, 30, fill=LARANJA, w=700, sw=4, anchor='lm', maxw=x1 - x0 - 230)
    else:
        txt(d, (tx + dx, y + h / 2), texto, tam, anchor='lm', maxw=x1 - tx - 100)
    if e > ok_em:
        s = 56 * pop((e - ok_em) / 0.25)
        (check if ok else cross)(d, x1 - 60 + dx, y + h / 2, s)
# ---------------- legenda palavra a palavra no topo, palavra atual na caixa de seleção
def tempos_palavras(linhas, segs):
    out = []
    for s, (a, b) in zip(linhas, segs):
        ws = s.split(); pesos = [len(w) + 2 for w in ws]; tot = sum(pesos); t = a
        grupo = []; grupos = []
        for w in ws:
            if grupo and (len(' '.join(grupo + [w])) > 18 or len(grupo) >= 3): grupos.append(grupo); grupo = []
            grupo.append(w)
        grupos.append(grupo)
        k = 0
        for g in grupos:
            itens = []
            for w in g:
                dd = (b - a) * pesos[k] / tot; itens.append((t, t + dd, w)); t += dd; k += 1
            out.append(itens)
    return out
def legenda(im, t, grupos, y=300):
    d = ImageDraw.Draw(im)
    for g in grupos:
        if g[0][0] <= t < g[-1][1] + 0.12:
            f = F(62, 900); esp = 22
            larg = [d.textlength(w, font=f) for _, _, w in g]; tot = sum(larg) + esp * (len(g) - 1)
            while tot > 790 and f.size > 30:
                f = F(f.size - 3, 900); larg = [d.textlength(w, font=f) for _, _, w in g]; tot = sum(larg) + esp * (len(g) - 1)
            x = W / 2 - tot / 2
            for (a, b, w), lw in zip(g, larg):
                atual = a <= t < b or (w == g[-1][2] and t >= b)
                if atual:
                    pad = 14; bx = (x - pad, y - f.size * 0.72, x + lw + pad, y + f.size * 0.72)
                    d.rectangle(bx, fill=(255, 122, 40, 60))
                    L = 18
                    for (cx, cy, sx, sy) in [(bx[0], bx[1], 1, 1), (bx[2], bx[1], -1, 1), (bx[0], bx[3], 1, -1), (bx[2], bx[3], -1, -1)]:
                        d.line((cx, cy, cx + sx * L, cy), fill=LARANJA, width=6); d.line((cx, cy, cx, cy + sy * L), fill=LARANJA, width=6)
                    d.rectangle(bx, outline=(255, 122, 40, 150), width=2)
                cor = (255, 255, 255) if atual else ((205, 195, 180) if a <= t else (120, 112, 104))
                d.text((x, y), w, font=f, fill=cor, stroke_width=5, stroke_fill='black', anchor='lm')
                x += lw + esp
            return
# ---------------- mascote fixo no canto
class Mascote:
    def __init__(self, path=os.path.join(AQUI, 'mascote-treinador.png'), h=430):
        im = Image.open(path).convert('RGBA'); self.im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); self.h = h
    def por(self, im, t, cx=250, base=1555, alpha=1.0):
        b = math.sin(t * 2.2) * 4
        m = self.im
        if alpha < 1:
            m = m.copy(); m.putalpha(m.getchannel('A').point(lambda v: int(v * alpha)))
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((cx - 110, base - 18, cx + 110, base + 14), fill=(0, 0, 0, int(150 * alpha)))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
        im.alpha_composite(m, (int(cx - m.width / 2), int(base - m.height + b)))
def boneco(path, h):
    im = Image.open(path).convert('RGBA'); return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
def poe(im, bn, cx, top, alpha=1.0, escala=1.0):
    if escala != 1.0: bn = bn.resize((max(1, int(bn.width * escala)), max(1, int(bn.height * escala))), Image.LANCZOS)
    if alpha < 1:
        bn = bn.copy(); bn.putalpha(bn.getchannel('A').point(lambda v: int(v * alpha)))
    im.alpha_composite(bn, (int(cx - bn.width / 2), int(top)))
# ---------------- gravação do app (CTA: nunca em tela cheia)
class App:
    def __init__(self, path, aw=420):
        pr = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path]).decode().strip().split(',')
        vw, vh = int(pr[0]), int(pr[1]); ah = int(round(vh * aw / vw / 2) * 2); self.aw, self.ah = aw, ah; self.fr = []
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={FPS},scale={aw}:{ah}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        while True:
            bb = p.stdout.read(aw * ah * 3)
            if len(bb) < aw * ah * 3: break
            self.fr.append(Image.frombytes('RGB', (aw, ah), bb))
    def quadro(self, e, w, alpha=255):
        fr = self.fr[min(max(0, int(e * FPS)), len(self.fr) - 1)]
        fr = fr.resize((w, int(self.ah * w / self.aw)), Image.LANCZOS).convert('RGBA')
        m = Image.new('L', fr.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, fr.size[0] - 1, fr.size[1] - 1), int(w * 0.07), fill=alpha); fr.putalpha(m)
        return fr
    def moldura(self, im, fr, x, y):
        d = ImageDraw.Draw(im); d.rounded_rectangle((x - 6, y - 6, x + fr.width + 6, y + fr.height + 6), int(fr.width * 0.08), outline=LARANJA, width=5)
        im.alpha_composite(fr, (int(x), int(y)))
