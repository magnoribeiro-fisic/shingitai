"""Reel 60 — "E se você passou as festas sem treinar e não perdeu quase nada?" (01/01/2027, sexta, COMENTÁRIOS). Base: render_reel57. Brutos: clean="Barras explosivas 3", explo="Muscle explosivo + barra aberta", aberta="Barra aberta e Muscle". Ogasawara 2013 + Bosquet 2013. Trabalha em /home/claude/r60.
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
os.chdir('/home/claude/r60')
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
MUS='/home/claude/mus/bejammin.mp3'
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
cut=[0,b(1),b(2),b(3),b(4),b(5),b(6),b(7),b(8),b(9),T]
plan=[('clean',0.0,None,0),   # 0 gancho: barra explosiva até a cintura + muscle up (quadro 0)
      ('explo',5.0,None,0),   # 1 mito: barra aberta
      ('aberta',0.0,None,1),  # 2 estudo (desfocado)
      ('explo',10.5,None,1),  # 3 resultado (desfocado)
      ('explo',0.0,None,0),   # 4 voltou a crescer: barras explosivas
      ('aberta',4.8,None,1),  # 5 meta-análise (desfocado)
      ('explo',2.6,None,0),   # 6 é não voltar
      ('aberta',7.0,None,0),  # 7 1ª semana: pronada largura do ombro (boneco militar)
      ('explo',15.2,None,1),  # 8 pergunta (desfocado)
      ('clean',0.0,None,0)]   # 9 CTA: mesmo clipe do gancho (loop)
SRC_END={'clean':5.79,'explo':19.87,'aberta':13.48}
if not os.path.exists('bg.mp4'):
    parts=[]
    for k,(src,x,sp,blur) in enumerate(plan):
        d=cut[k+1]-cut[k]
        if sp is None:
            avail=SRC_END[src]-x-0.05
            sp=1.0 if avail>=d else max(0.75,avail/d)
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
def calendar(d,cx,cy,s,top,big,col=RED):
    w=s;h=int(s*1.05)
    d.rounded_rectangle((cx-w/2,cy-h/2,cx+w/2,cy+h/2),int(s*0.12),fill=(245,245,240),outline='black',width=7)
    d.rounded_rectangle((cx-w/2,cy-h/2,cx+w/2,cy-h/2+s*0.3),int(s*0.12),fill=col,outline='black',width=7)
    d.rectangle((cx-w/2+4,cy-h/2+s*0.18,cx+w/2-4,cy-h/2+s*0.3),fill=col)
    d.text((cx,cy-h/2+s*0.16),top,font=F(int(s*0.16)),fill='white',anchor='mm')
    d.text((cx,cy+s*0.15),big,font=F(int(s*0.42)),fill=(20,20,20),anchor='mm')
def timeline(d,y,blocks,prog,label):
    # blocos: lista de (semanas, cor); 24 semanas no total
    x0,x1=170,910;tot=sum(b for b,_ in blocks);x=x0;acc=0
    txt(d,(x0,y-58),label,F(42,900),anchor='lm',sw=6,maxw=700)
    for wks,col in blocks:
        seg=(x1-x0)*wks/tot
        vis=max(0,min(1,(prog*tot-acc)/wks))
        d.rectangle((x,y-30,x+seg,y+30),fill=(35,35,35),outline='black',width=5)
        if vis>0: d.rectangle((x+4,y-26,x+4+(seg-8)*vis,y+26),fill=col)
        x+=seg;acc+=wks
    d.rectangle((x0,y-30,x1,y+30),outline='white',width=3)
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0;capy=1330
    # 0 — gancho já no quadro 0 (some quando começa a fala 1)
    if t<L(1)[0]:
        dark=0.18
        calendar(d,540,330,190,'JAN','01')
        txt(d,(540,540),'E SE VOCÊ FICOU',fM)
        txt(d,(540,655),'AS FESTAS',F(128),fill=YEL,sw=11)
        txt(d,(540,770),'SEM TREINAR',fM)
        txt(d,(540,865),'E NÃO PERDEU QUASE NADA?',F(52),fill=GREEN,sw=7)
        capy=None
    a,bq=L(1)
    if a<=t<bq:
        dark=0.4;e=t-a
        txt(d,(540,300),'DIAS SEM TREINAR',F(64),sw=8)
        n=min(14,int(max(0,e-0.3)/1.6*14))
        calendar(d,540,560,260,'PARADO',str(n))
        if e>1.9:
            txt(d,(540,820),'= MESES NO LIXO?',F(66),fill=RED,sw=8)
        if e>3.2:
            cross(d,200,960,60);txt(d,(255,960),'DESISTE DO ANO',F(56),anchor='lm',sw=7,maxw=650)
        capy=1330
    a,bq=L(2)
    if a<=t<bq:
        dark=0.5;e=t-a
        txt(d,(540,300),'ESTUDO · 2013',fT,fill=YEL)
        txt(d,(540,395),'Ogasawara e colaboradores',F(40,700),sw=5)
        txt(d,(540,445),'Eur J Appl Physiol',F(36,700),sw=5)
        G=GREEN;P=(110,110,110)
        if e>0.9:
            timeline(d,620,[(24,G)],ease((e-0.9)/2.5),'GRUPO 1 · SEM PARAR')
        if e>1.6:
            timeline(d,820,[(6,G),(3,P),(6,G),(3,P),(6,G)],min(1,max(0,(e-1.6)/3.0)),'GRUPO 2 · COM PAUSAS')
        if e>2.6:
            txt(d,(540,930),'PAUSA DE 3 SEMANAS',F(44,900),fill=(200,200,200),sw=6)
            txt(d,(540,990),'A CADA 6 DE TREINO',F(44,900),fill=GREEN,sw=6)
        capy=1330
    a,bq=L(3)
    if a<=t<bq:
        dark=0.55;e=t-a
        txt(d,(540,300),'6 MESES DEPOIS',fT,fill=YEL)
        base=900
        for k,(lab,x) in enumerate([('FORÇA',330),('MÚSCULO',750)]):
            st=0.5+k*1.2;p=ease((e-st)/0.8)
            if e>st:
                h=int(330*p)
                d.rectangle((x-150,base-h,x-10,base),fill=GREEN,outline='black',width=6)
                d.rectangle((x+10,base-int(h*0.97),x+150,base),fill=(120,200,255),outline='black',width=6)
                txt(d,(x,base+55),lab,F(48,900),sw=6,maxw=380)
        d.line((170,base,910,base),fill='black',width=8);d.line((170,base,910,base),fill='white',width=4)
        txt(d,(330,base+115),'sem parar',F(34,700),fill=GREEN,sw=5,maxw=320)
        txt(d,(750,base+115),'com pausas',F(34,700),fill=(120,200,255),sw=5,maxw=320)
        if e>2.8:
            check(d,230,1120,64);txt(d,(290,1120),'PARECIDOS',F(70),fill=GREEN,anchor='lm',sw=8,maxw=600)
        capy=1330
    a,bq=L(4)
    if a<=t<bq:
        dark=0.35;e=t-a
        txt(d,(540,290),'DEPOIS DE CADA PAUSA',F(58),sw=8)
        # curva: sobe, pausa, volta a subir rápido
        pts=[(180,760),(360,640),(430,665),(560,540),(630,565),(900,380)]
        prog=ease(e/1.8);n=len(pts)-1;segf=prog*n
        draw=pts[:int(segf)+1]
        if int(segf)<n:
            (x1,y1),(x2,y2)=pts[int(segf)],pts[int(segf)+1];f=segf-int(segf)
            draw=draw+[(x1+(x2-x1)*f,y1+(y2-y1)*f)]
        if len(draw)>1:
            d.line(draw,fill='black',width=22,joint='curve');d.line(draw,fill=GREEN,width=12,joint='curve')
        for (xa,xb) in [(360,430),(560,630)]:
            if prog*n>(1 if xa==360 else 3):
                txt(d,((xa+xb)/2,720 if xa==360 else 610),'pausa',F(30,800),fill=(210,210,210),sw=4)
        if e>1.2: txt(d,(540,1160),'VOLTOU A CRESCER',F(66),sw=8)
        if e>1.6: txt(d,(540,1260),'RÁPIDO',F(96),fill=GREEN,sw=10)
        capy=1420
    a,bq=L(5)
    if a<=t<bq:
        dark=0.55;e=t-a
        txt(d,(540,290),'META-ANÁLISE · 2013',F(84),fill=YEL,sw=9)
        txt(d,(540,370),'Bosquet e colaboradores',F(40,700),sw=5)
        txt(d,(540,420),'Scand J Med Sci Sports',F(36,700),sw=5)
        n=int(103*ease((e-0.4)/2.0)) if e>0.4 else 0
        txt(d,(540,540),f'{n} ESTUDOS',F(92),sw=9)
        if e>3.2:
            # tempo parado (x) × perda (y)
            ox,oy=200,1000
            d.line((ox,oy,900,oy),fill='black',width=9);d.line((ox,oy,900,oy),fill='white',width=4)
            d.line((ox,650,ox,oy),fill='black',width=9);d.line((ox,650,ox,oy),fill='white',width=4)
            p=ease((e-3.4)/1.6)
            xe=ox+(680)*p
            curve=[(ox+k,680+int(300*(k/680)**1.6)*0+int(0)) for k in range(0,1)]
            cv=[]
            for k in range(0,int(680*p)+1,10):
                cv.append((ox+k,690+260*(k/680)**1.5))
            if len(cv)>1:
                d.line(cv,fill='black',width=20,joint='curve');d.line(cv,fill=RED,width=11,joint='curve')
            txt(d,(560,1050),'TEMPO PARADO →',F(40,900),sw=6)
            txt(d,(250,630),'FORÇA',F(36,900),sw=5,anchor='lm')
        if e>5.0:
            txt(d,(540,1160),'MAIS TEMPO = MAIS PERDA',F(58),fill=RED,sw=8)
        capy=None if e>3.2 else 1330
    a,bq=L(6)
    if a<=t<bq:
        dark=0.35;e=t-a
        txt(d,(540,330),'O PROBLEMA',fM)
        txt(d,(540,430),'NÃO É A PAUSA',F(84),sw=9)
        if e>1.3:
            txt(d,(540,1230),'É NÃO',F(110),fill=YEL,sw=10)
            txt(d,(540,1350),'VOLTAR',F(150),fill=YEL,sw=12)
        capy=None
    a,bq=L(7)
    if a<=t<bq:
        e=t-a;dark=0.66 if e<3.4 else 0.2
        topword(d,'1ª SEMANA: MAIS LEVE',GREEN)
        if e<3.4:
            bn=BA if int(e/0.85)%2==0 else BB
            put(im,bn,540,380,ease(e/0.3)*(1 if e<3.0 else max(0,(3.4-e)/0.4)))
            if e>0.5: txt(d,(540,1250),'BARRA: DORSAL + BÍCEPS',F(50),fill=RED,sw=7)
        items=[('BARRAS LONGE DA FALHA',1.6),('FLEXÕES',3.9),('PENDURADO ATIVO',4.9)]
        for j,(s,st) in enumerate(items):
            if e>st:
                y=1340+j*95;check(d,200,y,56);txt(d,(255,y),s,F(54,900),sw=7,anchor='lm',maxw=680)
        capy=None
    a,bq=L(8)
    if a<=t<bq:
        dark=0.45;e=t-a
        txt(d,(540,300),'QUANTOS DIAS',fT,fill=YEL)
        txt(d,(540,400),'VOCÊ FICOU SEM TREINAR?',F(58),sw=8)
        for j,s in enumerate(['1 A 7 DIAS','8 A 14 DIAS','MAIS DE 15']):
            if e>0.8+j*0.45:
                y=540+j*120
                d.rounded_rectangle((250,y-45,830,y+45),45,outline='white',width=5)
                txt(d,(540,y),s,F(54),sw=7)
        if e>2.2:
            d.rounded_rectangle((170,930,910,1040),40,fill=(255,255,255),outline='black',width=5)
            typed='uns 10 dias kkk volto segunda'[:max(0,int((e-2.4)/0.06))]
            d.text((215,985),typed if typed else 'Adicione um comentário…',font=F(42,700),fill=((20,20,20) if typed else (140,140,140)),anchor='lm')
        capy=1330
    if capy:
        for (ca,cb,s) in caps:
            if ca<=t<cb: txt(d,(540,capy),s.upper().replace('…',''),fc,sw=9)
    a9=L(9)[0];rem=T-t
    if t>=a9 and rem>4.0:
        dark=max(dark,0.15)
        txt(d,(540,330),'QUER VOLTAR',F(80),sw=9)
        txt(d,(540,440),'COM TUDO EM 2027?',F(70),fill=YEL,sw=8)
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
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL60.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    bb=rd.stdout.read(W*H*3)
    if len(bb)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),bb),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
