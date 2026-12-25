"""Reel 57 — "E se você estiver fazendo só metade de cada barra?" (25/12/2026, sexta, VIRALIZAR COMENTÁRIOS)
Molde: DhJFKZzBAGO (@protocolotreino3d) — gancho diagnóstico "se X acontece, você só treina metade" + 1 palavra grande
no topo por fase + boneco com o músculo acendendo + pergunta que provoca resposta + CTA palavra-chave.
Conteúdo nosso: amplitude completa na barra (Pinto et al., 2012, JSCR) + 3 fases (embaixo, meio, em cima).
Base: render_reel51_pendurado_saude.py. Trabalha em /home/claude/r57.
Fundo (regata preta + short branco, parque, céu azul, sem carga, sem cortes dentro das reps):
  raw/iso.mov   = PARA EDITAR/"Educativo barras isométricas" (1vAa6dC-…, 1080x1920 30 fps, 11,9 s)
  raw/front.mov = PARA EDITAR/"Barra + front +" (1AeHkwqznd4V…, 4K60, 25 s)
Bonecos: app/bonecos/barra-pronada-militar-a/b.webp sem o fundo branco (remover_fundo_branco_bonecos_app.py) — dorsal forte, bíceps médio.
App no CTA: "CTA app - Forca 80 circuitos e boneco 3D (recorte 21-12).mp4" (sobreposto, nunca em tela cheia).
Uso: python3 render.py            -> REEL57.mp4
     python3 render.py 0 5.2 ...  -> só quadros de conferência em chk/
"""
import json, subprocess, os, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir('/home/claude/r57')
W,H,FPS=1080,1920,30
FONT='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def F(sz,w=900):
    f=ImageFont.truetype(FONT,sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    f._w=w
    return f
lines=json.load(open('linhas.json'))
ATEMPO=1.06; GAP=0.14
segs=[];t=0.05
for i,_ in enumerate(lines):
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'voz/l{i:02d}.wav']))/ATEMPO
    segs.append((t,t+d)); t+=d+GAP
T=round(segs[-1][1]+0.6,2); print('duracao',T)
L=lambda i:segs[i]
ONLY_FRAMES=len(sys.argv)>1
MUS='/home/claude/mus/beatthee.mp3'
# ---------- áudio
if not ONLY_FRAMES or not os.path.exists('audio.m4a'):
    inputs=[];flt=[]
    for i,(a,b) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-i',MUS]
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# ---------- fundo: (arquivo, início no bruto, velocidade, desfocar) por trecho; trechos seguem as falas
b=lambda i:L(i)[0]
cut=[0,b(1),b(2),b(4),b(5),b(6),b(7),b(8),b(9),T]
plan=[('front',9.4,None,0),   # 0 gancho: muscle up saindo do L
      ('iso',7.0,None,0),     # 1 diagnóstico: posições no meio do caminho
      ('front',12.5,None,1),  # 2-3 estudo (desfocado)
      ('front',0.0,None,0),   # 4 amplitude: barra completa até o L
      ('front',6.6,0.5,0),    # 5 embaixo: braço esticado (câmera lenta, 60 fps)
      ('front',13.0,0.5,0),   # 6 meio: cotovelo dobrado
      ('iso',1.0,None,0),     # 7 em cima: queixo acima da barra + descida
      ('front',17.0,None,1),  # 8 pergunta (desfocado)
      ('front',8.5,None,0)]   # 9 CTA: muscle up (volta pro começo = loop)
SRC_END={'iso':11.94,'front':25.0}
if not os.path.exists('bg.mp4'):
    parts=[]
    for k,(src,x,sp,blur) in enumerate(plan):
        d=cut[k+1]-cut[k]
        if sp is None:
            avail=SRC_END[src]-x-0.05
            sp=1.0 if avail>=d else max(0.8,avail/d)
        need=d*sp
        vf=f'setpts=(PTS-STARTPTS)/{sp},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps={FPS},setsar=1'
        if blur: vf+=',gblur=sigma=18'
        o=f'bg{k}.mp4'
        subprocess.run(['ffmpeg','-v','error','-y','-threads','2','-ss',str(x),'-t',f'{need+0.1:.3f}','-i',f'raw/{src}.mov','-an','-vf',vf,'-t',f'{d:.3f}',
                        '-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',o],check=True)
        real=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',o]))
        print('trecho',k,src,x,'vel',round(sp,3),'dur',round(d,2),'real',round(real,2))
        if real<d-0.05: print('  AVISO clipe curto')
        parts.append(o)
    open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-r',str(FPS),'-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','bg.mp4'],check=True)
# ---------- app (CTA, nunca em tela cheia)
app=[]
aw=420;ah=int(round(1558*aw/720/2)*2)
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app.mp4','-vf',f'fps={FPS},scale={aw}:{ah}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
while True:
    bb=p.stdout.read(aw*ah*3)
    if len(bb)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),bb))
def appfr(e,w,alpha=255):
    fr=app[min(int(e*FPS),len(app)-1)]
    fr=fr.resize((w,int(ah*w/aw)),Image.LANCZOS).convert('RGBA')
    m=Image.new('L',fr.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,fr.size[0]-1,fr.size[1]-1),int(w*0.07),fill=alpha);fr.putalpha(m)
    return fr
# ---------- bonecos (sem cartão branco atrás)
def fit(im,h): return im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
BA=fit(Image.open('bon/barra-pronada-militar-a.png').convert('RGBA'),820)
BB=fit(Image.open('bon/barra-pronada-militar-b.png').convert('RGBA'),820)
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60);GREY=(160,160,160)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def check(d,x,y,s,c=GREEN):
    pts=[(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)]
    d.line(pts,fill='black',width=int(s*0.34),joint='curve');d.line(pts,fill=c,width=int(s*0.2),joint='curve')
def cross(d,x,y,s,c=RED):
    for (a,bq) in [((x-s/2,y-s/2),(x+s/2,y+s/2)),((x-s/2,y+s/2),(x+s/2,y-s/2))]:
        d.line([a,bq],fill='black',width=int(s*0.34));d.line([a,bq],fill=c,width=int(s*0.2))
def put(im,bn,cx,top,alpha=1.0):
    if alpha<1:
        bn=bn.copy();bn.putalpha(bn.getchannel('A').point(lambda v:int(v*alpha)))
    im.alpha_composite(bn,(int(cx-bn.width/2),int(top)))
def arrow(d,x1,y1,x2,y2,c=RED,w=14):
    ang=math.atan2(y2-y1,x2-x1);hl=w*2.6
    p1=(x2-hl*math.cos(ang-0.5),y2-hl*math.sin(ang-0.5));p2=(x2-hl*math.cos(ang+0.5),y2-hl*math.sin(ang+0.5))
    d.line((x1,y1,x2,y2),fill='black',width=w+8);d.polygon([(x2+4*math.cos(ang),y2+4*math.sin(ang)),p1,p2],fill='black')
    d.line((x1,y1,x2,y2),fill=c,width=w);d.polygon([(x2,y2),p1,p2],fill=c)
def rombar(d,y,frac,col):
    # barra de amplitude (0 → 100%)
    x0,x1=190,890
    d.rounded_rectangle((x0,y-26,x1,y+26),26,fill=(30,30,30),outline='black',width=6)
    if frac>0.02: d.rounded_rectangle((x0+6,y-20,x0+6+(x1-x0-12)*frac,y+20),20,fill=col)
    d.rounded_rectangle((x0,y-26,x1,y+26),26,outline='white',width=3)
# legendas em blocos (exceto a do CTA)
caps=[]
for i,(s,(a,bq)) in enumerate(zip(lines,segs)):
    if i==len(lines)-1: continue
    ws=s.split();chunks=[];cur=[]
    for w in ws:
        if cur and (len(' '.join(cur+[w]))>15 or len(cur)>=3): chunks.append(cur);cur=[]
        cur.append(w)
    chunks.append(cur)
    tot=sum(len(' '.join(c))+2 for c in chunks);tt=a
    for c in chunks:
        dd=(bq-a)*(len(' '.join(c))+2)/tot;caps.append((tt,tt+dd,' '.join(c)));tt+=dd
fc=F(76);fT=F(110);fM=F(70);fS=F(52,800)
def topword(d,s,col=YEL):
    # 1 palavra grande no topo (molde DhJFKZzBAGO)
    txt(d,(540,300),s,F(112),fill=col,sw=10)
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0;capy=1300
    # 0 — gancho já no quadro 0 (some em 4,4 s)
    if t<4.4:
        dark=0.22
        txt(d,(540,1130),'E SE VOCÊ SÓ FAZ',fM)
        txt(d,(540,1250),'METADE',F(132),fill=YEL,sw=11)
        txt(d,(540,1370),'DE CADA BARRA?',fM)
        rombar(d,1480,0.5,RED)
        txt(d,(540,1480),'50%',F(40,900),sw=5)
        capy=None
    a,bq=L(1)
    if a<=t<bq and t>=4.4:
        dark=0.35;e=t-a
        topword(d,'METADE?',RED)
        rows=[('BRAÇO NÃO ESTICA','LÁ EMBAIXO',0.9),('QUEIXO NÃO PASSA','DA BARRA',2.6)]
        for j,(r1,r2,tt0) in enumerate(rows):
            if e>tt0-1.4:
                y=470+j*190
                cross(d,200,y+30,64)
                txt(d,(265,y),r1,F(54),anchor='lm',maxw=670,sw=7)
                txt(d,(265,y+66),r2,F(54),fill=YEL,anchor='lm',maxw=670,sw=7)
        capy=1330
    a,bq=L(2)
    if a<=t<bq:
        dark=0.45;e=t-a
        txt(d,(540,330),'ESTUDO · 2012',fT,fill=YEL)
        txt(d,(540,425),'Pinto e colaboradores · JSCR',F(40,700),sw=5)
        if e>1.4: txt(d,(540,530),'10 SEMANAS',fM)
        if e>3.6:
            txt(d,(540,660),'GRUPO 1',F(46,900),sw=6);rombar(d,730,ease((e-3.6)/0.8),GREEN);txt(d,(540,800),'MOVIMENTO COMPLETO',F(44,900),fill=GREEN,sw=6)
        if e>5.4:
            txt(d,(540,900),'GRUPO 2',F(46,900),sw=6);rombar(d,970,0.5*ease((e-5.4)/0.6),GREY);txt(d,(540,1040),'SÓ METADE',F(44,900),sw=6)
        capy=1330
    a,bq=L(3)
    if a<=t<bq:
        dark=0.55;e=t-a
        txt(d,(540,330),'GANHO DE FORÇA',fM,fill=YEL)
        e3=ease((e-0.3)/1.0);base=1010
        h1=int(450*e3);h2=int(280*min(1,max(0,(e-2.6)/0.8)))
        d.rectangle((230,base-h1,430,base),fill=GREEN,outline='black',width=6)
        if e>2.6: d.rectangle((650,base-h2,850,base),fill=GREY,outline='black',width=6)
        d.line((180,base,900,base),fill='black',width=8);d.line((180,base,900,base),fill='white',width=4)
        txt(d,(330,base+50),'COMPLETO',F(44,900),sw=6);txt(d,(750,base+50),'METADE',F(44,900),sw=6)
        if e>1.0: txt(d,(330,base-h1-55),'+25,7%',F(62),fill=GREEN,sw=8,maxw=330)
        if e>3.3: txt(d,(750,base-h2-55),'+16%',F(62),sw=8,maxw=330)
        if e>4.0: check(d,330,base-h1-140,70)
        capy=1330
    a,bq=L(4)
    if a<=t<bq:
        dark=0.3;e=t-a
        txt(d,(540,330),'VOCÊ FICA FORTE',fM)
        txt(d,(540,425),'NA AMPLITUDE',fT,fill=YEL)
        if e>1.4: txt(d,(540,525),'QUE VOCÊ TREINA',fM)
        capy=1330
    a,bq=L(5)
    if a<=t<bq:
        dark=0.6;e=t-a
        topword(d,'1 · EMBAIXO')
        put(im,BA,540,380,ease(e/0.3))
        sc=BA.height/640;bx=540-BA.width/2
        if e>0.6: txt(d,(540,1250),'COSTAS (DORSAL) LIGADAS',F(48),fill=RED,sw=7)
        for j,s in enumerate(['BRAÇO ESTICADO','OMBRO FIRME']):
            if e>0.5+j*1.3:
                y=1340+j*85;check(d,215,y,54);txt(d,(265,y),s,F(54,900),sw=7,anchor='lm',maxw=640)
        capy=None
    a,bq=L(6)
    if a<=t<bq:
        dark=0.6;e=t-a
        topword(d,'2 · NO MEIO')
        put(im,BB,540,380,ease(e/0.3))
        sc=BB.height/640;bx=540-BB.width/2
        if e>0.6: txt(d,(540,1250),'DORSAL + BÍCEPS',F(48),fill=RED,sw=7)
        if e>1.2: txt(d,(540,1340),'COTOVELO → COSTELA',F(56),sw=7)
        if e>2.6: txt(d,(540,1420),'A PARTE MAIS PESADA',F(52),fill=RED,sw=7)
        capy=None
    a,bq=L(7)
    if a<=t<bq:
        dark=0.15;e=t-a
        topword(d,'3 · EM CIMA',GREEN)
        if e>0.4:
            check(d,215,1180,54);txt(d,(265,1180),'QUEIXO ACIMA DA BARRA',F(52,900),sw=7,anchor='lm',maxw=640)
        if e>2.4:
            check(d,215,1270,54);txt(d,(265,1270),'DESCE DEVAGAR',F(52,900),sw=7,anchor='lm',maxw=640)
        capy=1420
    a,bq=L(8)
    if a<=t<bq:
        dark=0.45;e=t-a
        txt(d,(540,330),'ONDE VOCÊ TRAVA?',fT,fill=YEL)
        for j,s in enumerate(['EMBAIXO','NO MEIO','EM CIMA']):
            if e>0.8+j*0.45:
                y=480+j*120
                d.rounded_rectangle((250,y-45,830,y+45),45,outline='white',width=5)
                txt(d,(540,y),s,F(54),sw=7)
        if e>2.4:
            d.rounded_rectangle((170,880,910,990),40,fill=(255,255,255),outline='black',width=5)
            typed='no meio, sempre kkk'[:max(0,int((e-2.6)/0.07))]
            d.text((215,935),typed if typed else 'Adicione um comentário…',font=F(44,700),fill=((20,20,20) if typed else (140,140,140)),anchor='lm')
        capy=1330
    if capy:
        for (ca,cb,s) in caps:
            if ca<=t<cb: txt(d,(540,capy),s.upper().replace('…',''),fc,sw=9)
    # CTA (linha 9): faltando 4 s canto semitransparente; faltando 2 s centro forte. App sobreposto, nunca em tela cheia.
    a9=L(9)[0];rem=T-t
    if t>=a9 and rem>4.0:
        txt(d,(540,1330),'E SE VOCÊ QUER DESTRAVAR',F(60),sw=8)
    if rem<=4.0:
        e=4.0-rem
        if rem>2.0:
            dark=max(dark,0.15)
            ct=Image.new('RGBA',(W,H),(0,0,0,0));cd=ImageDraw.Draw(ct)
            txt(cd,(160,1180),'Comenta',F(50,800),sw=6,anchor='lm')
            txt(cd,(160,1250),'"TREINO"',F(70),fill=YEL,sw=7,anchor='lm')
            txt(cd,(160,1315),'que te envio o link do meu',F(32,700),sw=5,anchor='lm')
            txt(cd,(160,1355),'aplicativo personalizado',F(32,700),sw=5,anchor='lm')
            ct.putalpha(Image.eval(ct.getchannel('A'),lambda v:int(v*0.65)));im.alpha_composite(ct)
            im.alpha_composite(appfr(e,250,150),(1080-150-250,820))
        else:
            dark=max(dark,0.6)
            txt(d,(540,300),'Comenta',F(66,800))
            txt(d,(540,405),'"TREINO"',F(120),fill=YEL,sw=10)
            txt(d,(540,500),'que te envio o link do meu',F(42,800),sw=6)
            txt(d,(540,555),'APLICATIVO PERSONALIZADO',F(52),fill=GREEN,sw=7)
            fr=appfr(e,330)
            im.alpha_composite(fr,((W-fr.size[0])//2,640))
            txt(d,(540,640+fr.size[1]+55),'80 CIRCUITOS com boneco 3D',F(44,900),sw=6)
    return im,dark
def frame_at(bg,t):
    ov,dark=overlay(t)
    if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
    bg=bg.convert('RGBA');bg.alpha_composite(ov);return bg.convert('RGB')
if ONLY_FRAMES:
    os.makedirs('chk',exist_ok=True)
    for tt in [float(x) for x in sys.argv[1:]]:
        bgf=subprocess.check_output(['ffmpeg','-v','error','-ss',str(tt),'-i','bg.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        frame_at(Image.frombytes('RGB',(W,H),bgf[:W*H*3]),tt).save(f'chk/f_{tt:05.2f}.jpg',quality=85)
    sys.exit()
rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL57.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    bb=rd.stdout.read(W*H*3)
    if len(bb)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),bb),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
