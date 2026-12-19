import json, subprocess, os, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir('/home/claude/r48')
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
ONLY_FRAMES=len(sys.argv)>1  # modo conferência: só quadros
if not ONLY_FRAMES:
    inputs=[];flt=[]
    for i,(a,b) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-i','/home/claude/mus/freepd.com/Backbeat.mp3']
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.11,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# --- fundo: clipes inteiros (sem cortar no meio da repetição), todos de regata preta + short branco
LAT0=28.38
plan=[('omb',0,9.5),('dma',0,10.7),('binc',0,4.68),('inc',0,3.5),('lat',0,4.59),('joe',0,8.25),('dma',10.7,16.5)]
if not os.path.exists('bg.mp4') or not ONLY_FRAMES:
    parts=[];acc=0
    for k,(nm,a,b) in enumerate(plan):
        d=min(b-a,T-acc)
        if d<=0: break
        o=f'bg{k}.mp4'
        vf=f'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},setsar=1'
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(d),'-i',f'raw/{nm}.mov','-an','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16',o],check=True)
        parts.append(o);acc+=d
    open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-c','copy','bg.mp4'],check=True)
    print('fundo',acc)
# --- app (CTA)
app=[]
probe=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0','raw/app_abd.mp4']).decode().strip().split(',')
aw=430;ah=int(round(int(probe[1])*430/int(probe[0])/2)*2)
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app_abd.mp4','-vf',f'fps={FPS},scale={aw}:{ah}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
while True:
    b=p.stdout.read(aw*ah*3)
    if len(b)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),b))
# --- bonecos (repintados pelo mapa: peito forte; frente do ombro e tríceps claros)
def fit(im,w):
    return im.resize((w,int(im.height*w/im.width)),Image.LANCZOS)
BT=fit(Image.open('bt.png').convert('RGBA'),700)
BB=fit(Image.open('bb.png').convert('RGBA'),760)
# cartão do presente desfocado (não dá para printar e ler)
card=Image.open('protocolo-prancha.png').convert('RGB').resize((300,375),Image.LANCZOS).filter(ImageFilter.GaussianBlur(7)).convert('RGBA')
cm=Image.new('L',card.size,0);ImageDraw.Draw(cm).rounded_rectangle((0,0,card.size[0]-1,card.size[1]-1),22,fill=255);card.putalpha(cm)
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def heart(d,cx,cy,s,fill):
    pts=[]
    for i in range(80):
        a=2*math.pi*i/80
        x=16*math.sin(a)**3; y=-(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))
        pts.append((cx+x*s/16,cy+y*s/16))
    d.polygon(pts,fill=fill,outline='black',width=max(4,int(s/12)))
def check(d,x,y,s,c=GREEN):
    d.line([(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)],fill='black',width=int(s*0.34),joint='curve')
    d.line([(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)],fill=c,width=int(s*0.2),joint='curve')
def put(im,b,cx,top,alpha=1.0):
    if alpha<1:
        b=b.copy();b.putalpha(b.getchannel('A').point(lambda v:int(v*alpha)))
    im.alpha_composite(b,(int(cx-b.width/2),int(top)))
def sharp(m,w=0.12):
    return max(0,min(1,(m-0.5)/w+0.5))
def pose(im,isdown,cx,yc,mix=None):
    # mix: 0=topo, 1=baixo (fusão curta entre as poses)
    m=1.0 if isdown else 0.0
    if mix is not None: m=sharp(mix)
    if m<1: put(im,BT,cx,yc-BT.height/2,1-m if m>0 else 1)
    if m>0: put(im,BB,cx,yc-BB.height/2+40,m)
caps=[]
for i,(s,(a,b)) in enumerate(zip(lines,segs)):
    if i==len(lines)-1: continue
    ws=s.split();chunks=[];cur=[]
    for w in ws:
        if cur and (len(' '.join(cur+[w]))>15 or len(cur)>=3): chunks.append(cur);cur=[]
        cur.append(w)
    chunks.append(cur)
    tot=sum(len(' '.join(c))+2 for c in chunks);tt=a
    for c in chunks:
        d=(b-a)*(len(' '.join(c))+2)/tot;caps.append((tt,tt+d,' '.join(c)));tt+=d
fc=F(76);fT=F(104);fM=F(68);fS=F(52,800);fB=F(150)
L=lambda i:segs[i]
# repetições reais do bruto "lat" (posição lateralizada): fundos ~0,5/1,75/3,0/4,0 s, topos ~0/1,1/2,4/3,5/4,5 s
LAT_EV=[(0,0),(0.5,1),(1.1,0),(1.75,1),(2.4,0),(3.0,1),(3.5,0),(4.0,1),(4.5,0)]
def lat_mix(tt):
    for (a,pa),(b,pb) in zip(LAT_EV,LAT_EV[1:]):
        if a<=tt<b:
            x=(tt-a)/(b-a); x=0.5-0.5*math.cos(math.pi*x)
            return pa+(pb-pa)*x
    return 0
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0
    # 0 — gancho já no quadro 0
    if t<4.6:
        dark=0.25
        pul=1+0.08*abs(math.sin(t*math.pi*1.6))
        heart(d,540,380,int(90*pul),(230,30,40))
        txt(d,(540,540),'E SE AS SUAS FLEXÕES',fM)
        txt(d,(540,625),'DISSESSEM COMO ESTÁ',fM)
        txt(d,(540,730),'SEU CORAÇÃO?',fT,fill=YEL)
    a,b=L(1)
    if a<=t<b:
        dark=0.5;e=t-a
        txt(d,(540,360),'HARVARD',fT,fill=YEL);txt(d,(540,450),'Yang e colaboradores · 2019',F(40,700),sw=5)
        if e>0.9: txt(d,(540,580),'1.104 BOMBEIROS',fM)
        if e>2.0: txt(d,(540,680),'10 ANOS',fM,fill=GREEN)
    a,b=L(2)
    if a<=t<b:
        dark=0.55;e=t-a
        txt(d,(540,330),'MÁXIMO DE FLEXÕES',fM);txt(d,(540,410),'NO RITMO DO METRÔNOMO',fS,fill=YEL)
        # 80 batidas/min: desce numa batida, sobe na outra (0,75 s cada)
        ph=(e/0.75)%2; mix=min(1,ph) if ph<1 else max(0,2-ph)
        mix=0.5-0.5*math.cos(math.pi*mix)
        pose(im,False,540,760,mix)
        beat=(e%0.75)<0.15
        d.ellipse((490,1010,590,1110),fill=(YEL if beat else (70,70,70)),outline='black',width=6)
        txt(d,(540,1160),'80 BATIDAS/MIN',F(40,800),sw=5)
    a,b=L(3)
    if a<=t<b:
        dark=0.6;e=t-a
        txt(d,(540,330),'RISCO CARDIOVASCULAR',fS,fill=YEL)
        txt(d,(320,430),'MENOS DE 10',F(46,800),sw=6);txt(d,(760,430),'MAIS DE 40',F(46,800),sw=6)
        e3=ease((e-0.5)/0.9)
        h1=int(380*e3); h2=int(380*0.04*e3)+6
        base=1000
        d.rectangle((230,base-h1,410,base),fill=RED,outline='black',width=6)
        d.rectangle((670,base-h2,850,base),fill=GREEN,outline='black',width=6)
        d.line((180,base,900,base),fill='black',width=8);d.line((180,base,900,base),fill='white',width=4)
        if e>1.6: txt(d,(320,base-h1-45),'100%',F(50),sw=6)
        if e>2.6:
            s=ease((e-2.6)/0.4)
            txt(d,(760,base-200),'-96%',F(int(60+60*s)),fill=GREEN,sw=9)
        if e>3.2: txt(d,(760,base-115),'de risco',F(44,800),sw=6)
    a,b=L(4)
    if a<=t<b:
        dark=0.4;e=t-a
        txt(d,(540,400),'ASSOCIAÇÃO',fM);txt(d,(540,480),'NÃO É PROMESSA',fS,fill=YEL)
        if e>2.3:
            txt(d,(540,620),'FORÇA NO PESO',fM);txt(d,(540,700),'DO CORPO',fM)
            txt(d,(540,780),'= SINAL DE SAÚDE',fM,fill=GREEN)
    a,b=L(5)
    if a<=t<b:
        dark=0.35;e=t-a
        txt(d,(540,400),'O NÚMERO SOBE',fM)
        n=int(10+30*ease((e-0.4)/2.4))
        txt(d,(540,560),f'{n}',F(190),fill=(GREEN if n>=40 else 'white'),sw=10)
        txt(d,(540,690),'FLEXÕES',fS)
    a,b=L(6)
    if a<=t<b:
        dark=0.3;e=t-a
        tl=t-LAT0
        if 0<=tl<4.55: pose(im,False,540,520,lat_mix(tl))
        else: pose(im,False,540,520,0)
        items=['CORPO RETO','PEITO QUASE NO CHÃO','BRAÇO ESTENDIDO EM CIMA']
        for j,s in enumerate(items):
            if e>0.8+j*1.5:
                y=840+j*78
                check(d,175,y,54)
                txt(d,(230,y),s,F(46,900),sw=6,anchor='lm',maxw=640)
    a,b=L(7)
    if a<=t<b:
        dark=0.4;e=t-a
        txt(d,(540,390),'FAZ O TESTE HOJE',fM,fill=YEL)
        txt(d,(540,500),'QUANTAS SAÍRAM?',fT)
        # caixa de comentário digitando um número
        d.rounded_rectangle((170,620,910,730),40,fill=(255,255,255),outline='black',width=5)
        typed='32 flexões'[:max(0,int((e-0.8)/0.12))]
        d.text((215,675),typed if typed else 'Adicione um comentário…',font=F(44,700),fill=((20,20,20) if typed else (140,140,140)),anchor='lm')
    for (ca,cb,s) in caps:
        if ca<=t<cb and not (L(6)[0]<=t<L(6)[1]): txt(d,(540,1290),s.upper().replace('…',''),fc,sw=9)
        elif ca<=t<cb: txt(d,(540,1330),s.upper(),fc,sw=9)
    # CTA (falado na linha 8): faixa + presente desfocado; faltando 4 s canto; faltando 2 s centro forte
    a8=L(8)[0];rem=T-t
    if t>=a8 and rem>4.3:
        dark=max(dark,0.35);e=t-a8
        txt(d,(540,380),'COMENTA "TREINO"',F(84),fill=YEL,sw=9)
        txt(d,(540,470),'e ganhe um PRESENTE',fS)
        c=card.copy();im.alpha_composite(c,(390,560))
        txt(d,(540,980),'PROTOCOLO DE PRANCHA',F(44,800),sw=6)
        fr=app[min(int(e*FPS),len(app)-1)].resize((230,int(ah*230/430))).convert('RGBA');fr.putalpha(120)
        im.alpha_composite(fr,(150,1060))
    if rem<=4.3:
        if rem>2.0:
            dark=max(dark,0.2)
            ct=Image.new('RGBA',(W,H),(0,0,0,0));cd=ImageDraw.Draw(ct)
            txt(cd,(160,1060),'Comenta',F(50,800),sw=6,anchor='lm');txt(cd,(160,1125),'"TREINO"',F(66),fill=YEL,sw=7,anchor='lm')
            txt(cd,(160,1185),'e ganhe o protocolo de prancha',F(32,700),sw=5,anchor='lm')
            txt(cd,(160,1225),'+ o link do meu aplicativo',F(32,700),sw=5,anchor='lm')
            ct.putalpha(Image.eval(ct.getchannel('A'),lambda v:int(v*0.6)));im.alpha_composite(ct)
            fr=app[min(int((4.3-rem)*FPS),len(app)-1)].resize((300,int(ah*300/430))).convert('RGBA');fr.putalpha(115)
            im.alpha_composite(fr,(1080-150-300,860))
        else:
            dark=max(dark,0.55)
            txt(d,(540,320),'Comenta',F(66,800));txt(d,(540,425),'"TREINO"',F(116),fill=YEL,sw=10)
            txt(d,(540,520),'e ganhe de presente o protocolo de prancha',F(36,800),sw=5)
            txt(d,(540,575),'+ o link do meu aplicativo personalizado',F(36,800),sw=5,fill=GREEN)
            fr=app[min(int((4.3-rem)*FPS),len(app)-1)].convert('RGBA')
            m=Image.new('L',fr.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,fr.size[0]-1,fr.size[1]-1),28,fill=255);fr.putalpha(m)
            sc=min(1,600/fr.size[1]);fr=fr.resize((int(fr.size[0]*sc),int(fr.size[1]*sc)))
            x0=(W-fr.size[0])//2+90
            c=card.resize((190,238));im.alpha_composite(c,(x0-215,760))
            im.alpha_composite(fr,(x0,660))
    return im,dark
def frame_at(bg,t):
    ov,dark=overlay(t)
    if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
    bg=bg.convert('RGBA');bg.alpha_composite(ov);return bg.convert('RGB')
if ONLY_FRAMES:
    ts=[float(x) for x in sys.argv[1:]]
    for tt in ts:
        bgf=subprocess.check_output(['ffmpeg','-v','error','-ss',str(tt),'-i','bg.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        frame_at(Image.frombytes('RGB',(W,H),bgf[:W*H*3]),tt).save(f'chk/f_{tt:05.2f}.jpg',quality=85)
    sys.exit()
rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL48.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    b=rd.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),b),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
