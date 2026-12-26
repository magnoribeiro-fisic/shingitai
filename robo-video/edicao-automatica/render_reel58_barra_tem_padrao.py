"""Reel 58 — "Barra fixa tem padrão" (26/12/2026, sábado, VENDAS) — 1º EXPLICADOR 3D (modelo 8)
Molde: DgRV2CoMzJG (@matheus.borges). Roteiro 1 do doc claude/estudo-matheus-borges-explicador-3d.md, adaptado:
a peça "amplitude" virou "corpo firme" (amplitude foi o tema do Reel 57, ontem) e o "40 exercícios" (não confirmado)
virou "80 circuitos no nível dois" (número confirmado do app Força de Lutador).
Ciência: Youdas et al. 2010 (JSCR) pegada supinada × pronada; Roig et al. 2009 (BJSM) excêntrico × concêntrico.
Trabalha em /home/claude/r58: voz/lNN.wav (gerar-voz.yml), linhas.json, bon/*.png, raw/app.mp4, música em /home/claude/mus.
Uso: python3 render.py -> REEL58.mp4 | python3 render.py 0 5.2 ... -> só quadros em chk/
"""
import json, subprocess, os, sys, math
sys.path.insert(0, '/home/claude/shingitai/robo-video/edicao-automatica/explicador3d')
from template_explicador3d import *
from PIL import Image, ImageDraw
os.chdir('/home/claude/r58')
linhas = json.load(open('linhas.json'))
ATEMPO = 1.05; GAP = 0.16
segs = []; t = 0.05
for i, _ in enumerate(linhas):
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'voz/l{i:02d}.wav'])) / ATEMPO
    segs.append((t, t + d)); t += d + GAP
T = round(segs[-1][1] + 0.55, 2); print('duracao', T)
L = lambda i: segs[i]
SO_QUADROS = len(sys.argv) > 1
MUS = '/home/claude/mus/backbeat.mp3'
if not os.path.exists('audio.m4a'):
    inp = []; flt = []
    for i, (a, b) in enumerate(segs):
        inp += ['-i', f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n = len(segs); inp += ['-stream_loop', '1', '-i', MUS]
    flt.append(''.join(f'[v{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.0}:d=1.0[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', ';'.join(flt), '-map', '[out]', '-t', str(T), '-ar', '44100', 'audio.m4a'], check=True)
fundo = Fundo(T=T); masc = Mascote(); app = App('raw/app.mp4')
def bn(nome, h):
    im = Image.open(f'bon/{nome}.png').convert('RGBA'); im = im.crop(im.getbbox()); return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
PB = bn('barra-pronada-militar-b', 520); PB2 = bn('barra-pronada-militar-b', 560); SB = bn('barra-supinada-militar-b', 560)
PA = bn('barra-pronada-militar-a', 660); PA5 = bn('barra-pronada-militar-a', 640); PB5 = bn('barra-pronada-militar-b', 640 * PB.height // PB.height)
# altura do boneco "b" igual à largura visual do "a" na descida: mesma escala da imagem original
_a = Image.open('bon/barra-pronada-militar-a.png'); _b = Image.open('bon/barra-pronada-militar-b.png')
ka = 640 / _a.crop(_a.getbbox()).height; PB5 = bn('barra-pronada-militar-b', int(_b.crop(_b.getbbox()).height * ka))
grupos = tempos_palavras(linhas, segs)
def e_in(i, t): return t - L(i)[0]
def em(i, t): a, b = L(i); a = 0 if i == 0 else a; return a <= t < (L(i + 1)[0] if i + 1 < len(segs) else T + 1)
def frac(i, f): a, b = L(i); return a + (b - a) * f  # instante em que a fala i chega à fração f
def cena0(im, t, alpha=1.0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    txt(d, (540, 470), 'BARRA FIXA', 104, fill=CREME, sw=8)
    txt(d, (540, 590), 'TEM PADRÃO', 118, fill=LARANJA, sw=9)
    poe(lay, PB, 560, 690)
    pecas = [('1', 'ESCÁPULA', 300, 790), ('2', 'PEGADA', 820, 790), ('3', 'CORPO', 300, 980), ('4', 'DESCIDA', 820, 980)]
    for k, (n, s, x, y) in enumerate(pecas):
        e = t - (1.5 + 0.35 * k)
        if e < 0: continue
        sc = pop(e / 0.3); w2, h2 = 115 * sc, 52 * sc
        card(lay, (x - w2, y - h2, x + w2, y + h2), min(1, e / 0.2))
        dd = ImageDraw.Draw(lay)
        if sc > 0.6:
            selo(dd, (x, y - 18 * sc), f'PEÇA {n}', sz=int(22 * sc))
            txt(dd, (x, y + 22 * sc), s, int(34 * sc), sw=4, maxw=210)
    if alpha < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    im.alpha_composite(lay)
def overlay(im, t):
    d = ImageDraw.Draw(im)
    if em(0, t): cena0(im, t)
    if em(1, t):
        e = e_in(1, t)
        linha_card(im, d, 470, 'corpo', 'TRAVA NA 1ª REPETIÇÃO?', e, ok=False, ok_em=0.7)
        te = frac(1, 0.62) - L(1)[0]
        if e > te:
            ee = e - te; sc = pop(ee / 0.35)
            card(im, (540 - 330 * sc, 660, 540 + 330 * sc, 660 + 330 * sc), min(1, ee / 0.2), glow=True)
            d = ImageDraw.Draw(im)
            if sc > 0.7:
                selo(d, (540, 720), 'PEÇA 1', sz=38); icone(d, 'escapula', 540, 820, 80, LARANJA)
                txt(d, (540, 930), 'ESCÁPULA', 92, fill=CREME, sw=7, maxw=620)
    if em(2, t):
        e = e_in(2, t)
        selo(d, (540, 430), 'PEÇA 1 · ESCÁPULA')
        poe(im, PA, 380, 480, ease(e / 0.3))
        # setas nos ombros: descem e vão para trás (boneco de costas)
        if e > 0.5:
            k = ease((e - 0.5) / 0.4)
            sx = 380; sy = 480 + int(PA.height * 0.40)
            for s_ in (-1, 1):
                seta(d, sx + s_ * 42, sy - 30, sx + s_ * 42, sy - 30 + 85 * k, LARANJA, 12)
        linha_card(im, d, 640, None, 'OMBRO DESCE', e - 0.8, x0=545, x1=935, h=100, ok_em=0.5, tam=40)
        linha_card(im, d, 770, None, 'VAI PRA TRÁS', e - frac(2, 0.6) + L(2)[0], x0=545, x1=935, h=100, ok_em=0.5, tam=40)
        if e > 1.6: txt(d, (740, 945), 'ANTES DE', 44, sw=5, maxw=380); txt(d, (740, 1000), 'DOBRAR O BRAÇO', 44, fill=LARANJA, sw=5, maxw=380)
    if em(3, t):
        e = e_in(3, t); t2 = frac(3, 0.52) - L(3)[0]
        selo(d, (540, 430), 'PEÇA 2 · PEGADA')
        poe(im, SB, 330, 490, ease(e / 0.3))
        if e > 0.4:
            txt(d, (330, 1085), 'PALMA PRA VOCÊ', 40, sw=5, maxw=380); txt(d, (330, 1135), '+ BÍCEPS', 46, fill=LARANJA, sw=6, maxw=380)
        if e > t2:
            poe(im, PB2, 760, 490, ease((e - t2) / 0.3)); d = ImageDraw.Draw(im)
            txt(d, (760, 1085), 'PALMA PRA FRENTE', 40, sw=5, maxw=380); txt(d, (760, 1135), '+ COSTAS', 46, fill=LARANJA, sw=6, maxw=380)
        if e > 1.2: txt(d, (640, 1205), 'Youdas e colaboradores · 2010 · JSCR', 28, fill=(220, 205, 185), w=600, sw=4, maxw=560)
    if em(4, t):
        e = e_in(4, t)
        selo(d, (540, 430), 'PEÇA 3 · CORPO FIRME')
        if e < 1.4:
            ang = 9 * math.sin(e * 6.5)
            r = PA.rotate(ang, resample=Image.BICUBIC, expand=True, center=(PA.width // 2, 40))
            poe(im, r, 620, 480, ease(e / 0.25)); d = ImageDraw.Draw(im)
            if e > 0.4: cross(d, 860, 600, 70); txt(d, (860, 680), 'BALANÇO', 34, sw=4, maxw=200)
        else:
            poe(im, PA, 620, 480); d = ImageDraw.Draw(im)
            for y in range(470, 1150, 36): d.line((620, y, 620, y + 18), fill=LARANJA, width=5)
            linha_card(im, d, 1150 - 120, 'corpo', 'SEM BALANÇO', e - 1.5, x0=400, x1=935, h=100, ok_em=0.4)
            d = ImageDraw.Draw(im)
            if e > 2.2: txt(d, (790, 640), 'FORÇA TODA', 38, sw=5, maxw=280); txt(d, (790, 690), 'NA PUXADA', 44, fill=LARANJA, sw=6, maxw=280)
    if em(5, t):
        e = e_in(5, t); t0 = frac(5, 0.45) - L(5)[0]
        selo(d, (540, 430), 'PEÇA 4 · DESCIDA LENTA')
        k = max(0, min(1, (e - t0) / 3.0))
        # descida: segura no topo (b), troca rápida no meio da contagem, termina pendurado (a)
        kk = max(0, min(1, (k - 0.45) / 0.15))
        if kk < 1: poe(im, PB5, 430, 480 + (PA5.height - PB5.height), (1 - kk) * ease(e / 0.3))
        if kk > 0: poe(im, PA5, 430, 480, kk)
        d = ImageDraw.Draw(im)
        cx, cy, r = 790, 720, 110
        card(im, (cx - r - 20, cy - r - 20, cx + r + 20, cy + r + 20), 1, raio=40); d = ImageDraw.Draw(im)
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * k, fill=LARANJA, width=16)
        n = 3 - int(min(2.999, k * 3)) if e > t0 else 3
        txt(d, (cx, cy - 8), str(n), 120, fill=CREME, sw=6); txt(d, (cx, cy + r + 70), 'SEGUNDOS', 36, sw=5, maxw=260)
        if e > 0.3: txt(d, (770, 1010), 'A PEÇA QUE', 44, sw=5, maxw=330); txt(d, (770, 1065), 'QUASE NINGUÉM USA', 44, fill=LARANJA, sw=5, maxw=330)
    if em(6, t):
        e = e_in(6, t)
        card(im, (150, 450, 930, 1110), ease(e / 0.3)); d = ImageDraw.Draw(im)
        icone(d, 'estudo', 230, 540, 64, LARANJA)
        txt(d, (290, 520), 'REVISÃO · 2009', 52, fill=LARANJA, anchor='lm', maxw=600, sw=5)
        txt(d, (290, 575), 'Roig e colaboradores · Br J Sports Med', 28, w=600, anchor='lm', maxw=600, sw=3)
        if e > 1.0:
            k = ease((e - 1.0) / 0.9)
            txt(d, (200, 690), 'TREINAR A DESCIDA', 40, anchor='lm', sw=5, maxw=680)
            d.rounded_rectangle((200, 730, 200 + 640 * k, 800), 20, fill=LARANJA, outline='black', width=4)
        if e > 2.6:
            k = ease((e - 2.6) / 0.7)
            txt(d, (200, 870), 'SÓ A SUBIDA', 40, anchor='lm', sw=5, maxw=680)
            d.rounded_rectangle((200, 910, 200 + 400 * k, 980), 20, fill=CINZA, outline='black', width=4)
        if e > 3.8:
            check(d, 790, 1040, 50 * pop((e - 3.8) / 0.25)); txt(d, (740, 1040), 'MAIS FORÇA', 44, fill=VERDE, anchor='rm', sw=6, maxw=500)
    if em(7, t):
        e = e_in(7, t)
        itens = [('escapula', 'ESCÁPULA'), ('pegada', 'PEGADA'), ('corpo', 'CORPO FIRME'), ('relogio', 'DESCIDA LENTA')]
        for k, (ic, s) in enumerate(itens):
            linha_card(im, d, 450 + k * 125, ic, s, e - 0.25 * k, h=105, ok_em=0.35 + 0.3 * k)
        d = ImageDraw.Draw(im)
        t2 = frac(7, 0.42) - L(7)[0]
        if e > t2:
            ee = e - t2
            linha_card(im, d, 965, 'app', 'MONTADO NO SEU NÍVEL', ee, x0=150, x1=930, h=100, ok_em=0.4, glow=True)
            if e > frac(7, 0.7) - L(7)[0]:
                d = ImageDraw.Draw(im); txt(d, (620, 1110), 'BONECO 3D MOSTRA O MÚSCULO', 38, fill=LARANJA, sw=5, maxw=600)
    if em(8, t):
        e = e_in(8, t); t2 = frac(8, 0.42) - L(8)[0]
        if e < t2 + 0.3:
            a = 1 - max(0, (e - t2) / 0.3); sc = pop(e / 0.3)
            card(im, (540 - 230 * sc, 620, 540 + 230 * sc, 620 + 300 * sc), a, glow=True); d = ImageDraw.Draw(im)
            if sc > 0.7 and a > 0.3: txt(d, (540, 720), '1', 140, fill=LARANJA, sw=7); txt(d, (540, 850), 'PEÇA SÓ', 60, sw=6)
        if e > t2:
            ee = e - t2; cols, rows = 8, 10; x0, y0, cw, ch = 160, 450, 95, 66
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            for j in range(cols * rows):
                if ee < j * 0.016: break
                c, r = j % cols, j // cols; x, y = x0 + c * cw, y0 + r * ch
                dl.rounded_rectangle((x + 4, y + 4, x + cw - 4, y + ch - 4), 10, fill=(24, 16, 12, 230), outline=(LARANJA if j % 4 == 0 else (150, 80, 40)) + (255,), width=3)
                dl.text((x + cw / 2, y + ch / 2), f'C{j+1}', font=F(22, 800), fill=CREME, anchor='mm')
            im.alpha_composite(lay); d = ImageDraw.Draw(im)
            if ee > 1.0:
                sc = pop((ee - 1.0) / 0.3)
                card(im, (540 - 330 * sc, 700, 540 + 330 * sc, 700 + 260 * sc), 1, glow=True); d = ImageDraw.Draw(im)
                if sc > 0.7: selo(d, (540, 760), 'NÍVEL 2 · FORÇA DE LUTADOR', sz=28); txt(d, (540, 870), '80 CIRCUITOS', 84, fill=LARANJA, sw=7, maxw=620)
    if em(9, t):
        e = e_in(9, t); rest = T - t
        txt(d, (540, 450), 'COMENTA', 76, fill=CREME, sw=7)
        txt(d, (540, 545), 'TREINO', 110, fill=LARANJA, sw=9)
        if rest > 2.0:
            fr = app.quadro(e, 260, 150); im.alpha_composite(fr, (650, 680))
        else:
            k = ease((2.0 - rest) / 0.35); w = int(260 + (300 - 260) * k)
            x = int(650 + (620 - w / 2 - 650) * k); y = int(680 + (630 - 680) * k)
            fr = app.quadro(e, w, int(150 + 105 * k)); app.moldura(im, fr, x, y)
        d = ImageDraw.Draw(im)
        txt(d, (620, 1340), 'que te envio o link do meu', 40, w=700, sw=5, maxw=560)
        txt(d, (620, 1395), 'APLICATIVO PERSONALIZADO', 46, fill=LARANJA, sw=6, maxw=560)
def quadro(t):
    im = fundo.frame(t); im.alpha_composite(vinheta())
    masc.por(im, t)
    overlay(im, t)
    legenda(im, max(t, 0.06), grupos)
    if t > T - 0.35:  # loop: emenda no quadro 0
        a = (t - (T - 0.35)) / 0.35
        z = fundo.frame(0); z.alpha_composite(vinheta()); masc.por(z, 0); cena0(z, 0); legenda(z, 0.06, grupos)
        im = Image.blend(im, z, a)
    return im.convert('RGB')
if SO_QUADROS:
    os.makedirs('chk', exist_ok=True)
    for s in sys.argv[1:]:
        quadro(float(s)).save(f'chk/q{float(s):05.2f}.jpg', quality=85)
    print([round(a, 2) for a, _ in segs]); sys.exit()
N = int(T * FPS)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', 'audio.m4a',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-maxrate', '3.6M', '-bufsize', '7M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                      '-movflags', '+faststart', '-shortest', 'REEL58.mp4'], stdin=subprocess.PIPE)
for i in range(N):
    p.stdin.write(quadro(i / FPS).tobytes())
    if i % 150 == 0: print('quadro', i, '/', N, flush=True)
p.stdin.close(); p.wait(); print('ok REEL58.mp4')
