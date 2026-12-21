import json, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# Reel 56 (21/12/2026, segunda, VIRALIZAR VISUALIZAÇÃO): "pov: os tipos da barra da praça"
# Molde: Dg5tv-7yWgL (@victorpareto, POV + desfile de tipos + o "nosso tipo" no fim). Base: render_reel50_flexao_supino.py
# Trabalha em /home/claude/r56 (linhas.json, voz/lNN.wav, raw/*.mov, raw/app.mp4, A.png B.png C.png)
os.chdir('/home/claude/r56')
W,H,FPS=1080,1920,30
FONT='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def F(sz,w=900):
    f=ImageFont.truetype(FONT,sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    f._w=w; return f
lines=json.load(open('linhas.json'))
ATEMPO=1.08; GAP=0.14
segs=[];t=0.05
for i,_ in enumerate(lines):
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'voz/l{i:02d}.wav']))/ATEMPO
    segs.append((t,t+d)); t+=d+GAP
T=round(segs[-1][1]+0.6,2); print('duracao',T)
L=lambda i:segs[i]
ONLY_FRAMES=len(sys.argv)>1
MUS='/home/claude/mus/freepd.com/Backbeat.mp3'
if not ONLY_FRAMES or not os.path.exists('audio.m4a'):
    inputs=[];flt=[]
    for i,(a,b) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-stream_loop','-1','-i',MUS]
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# --- fundo: real (regata preta + short branco, parque, sem carga, reps inteiras) + bonecos 3D (cenas paradas com zoom lento)
V1='raw/50891433309.mov'  # Muscle explosivo + barra aberta (0-4,6 s: 3 muscle ups; 9,4-15 s: barra aberta)
V2='raw/50891442941.mov'  # Barra aberta e Muscle (0-5,3 s: barras abertas; 7-13,4 s: muscle ups)
def b(i): return L(i)[0]
cut=[0,b(1),b(2),b(3),b(6),b(8),b(9),T]
plan=[('v',V1,0.0),('img','A.png','in'),('v',V1,9.4),('img','B.png','in'),('img','C.png','in'),('v',V2,0.0),('v',V1,0.0)]
if not os.path.exists('bg.mp4') or not ONLY_FRAMES:
    parts=[]
    for k,(kind,src,x) in enumerate(plan):
        d=cut[k+1]-cut[k]; o=f'bg{k}.mp4'
        if kind=='v':
            vf=f'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},setsar=1'
            subprocess.run(['ffmpeg','-v','error','-y','-ss',str(x),'-t',f'{d:.3f}','-i',src,'-an','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16',o],check=True)
            real=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',o]))
            if real<d-0.05: print('AVISO clipe curto',k,real,d)
        else:
            nf=int(round(d*FPS))+2
            vf=(f'scale=2160:-2,crop=2160:3840,zoompan=z=\'1+0.10*on/{nf}\':x=\'iw/2-(iw/zoom/2)\':y=\'ih/2-(ih/zoom/2)\':d={nf}:s=1080x1920:fps={FPS},setsar=1')
            subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',src,'-t',f'{d:.3f}','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o],check=True)
        parts.append(o)
    open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-r',str(FPS),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','bg.mp4'],check=True)
# --- app (CTA, nunca em tela cheia)
app=[]
aw,ah=430,int(round(1920*430/1080/2)*2)
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app.mp4','-vf',f'fps={FPS},scale={aw}:{ah}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
while True:
    bb=p.stdout.read(aw*ah*3)
    if len(bb)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),bb))
def appf(e): return app[int(e*FPS)%len(app)]
# rostos para "todo mundo para pra olhar"
def face(path,cx,cy,r=150,s=190):
    im=Image.open(path).convert('RGB').crop((cx-r,cy-r,cx+r,cy+r)).resize((s,s))
    m=Image.new('L',(s,s),0);ImageDraw.Draw(m).ellipse((0,0,s-1,s-1),fill=255)
    out=Image.new('RGBA',(s+12,s+12),(0,0,0,0));ImageDraw.Draw(out).ellipse((0,0,s+11,s+11),fill='white')
    im=im.convert('RGBA');im.putalpha(m);out.alpha_composite(im,(6,6));return out
FACES=[face('A.png',385,460),face('B.png',434,720),face('C.png',310,580)]
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60);BLUE=(80,170,255)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def check(d,x,y,s,c=GREEN):
    pts=[(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)]
    d.line(pts,fill='black',width=int(s*0.34),joint='curve');d.line(pts,fill=c,width=int(s*0.2),joint='curve')
def cross(d,x,y,s,c=RED):
    for p in (((x-s/2,y-s/2),(x+s/2,y+s/2)),((x+s/2,y-s/2),(x-s/2,y+s/2))):
        d.line(p,fill='black',width=int(s*0.34));d.line(p,fill=c,width=int(s*0.2))
def tag(d,y,num,s):
    # etiqueta do tipo: número em círculo amarelo + nome
    f=F(62);tw=d.textlength(s,font=f);x0=540-(tw+110)/2
    d.ellipse((x0,y-44,x0+88,y+44),fill=YEL,outline='black',width=6)
    d.text((x0+44,y),str(num),font=F(58),fill='black',anchor='mm')
    txt(d,(x0+110,y),s,f,anchor='lm',maxw=790-110)
caps=[]
for i,(s,(a,b_)) in enumerate(zip(lines,segs)):
    if i==len(lines)-1: continue
    ws=s.split();chunks=[];cur=[]
    for w in ws:
        if cur and (len(' '.join(cur+[w]))>15 or len(cur)>=3): chunks.append(cur);cur=[]
        cur.append(w)
    chunks.append(cur)
    tot=sum(len(' '.join(c))+2 for c in chunks);tt=a
    for c in chunks:
        d=(b_-a)*(len(' '.join(c))+2)/tot;caps.append((tt,tt+d,' '.join(c)));tt+=d
fc=F(74);fT=F(104);fM=F(66);fS=F(50,800);fs=F(40,700)
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0;blur=0;capy=1420
    # tarja POV (molde) durante o desfile
    if t<b(8):
        txt(d,(540,255),'pov: a barra da praça no domingo',F(40,700),sw=6)
    # 0 — gancho já no quadro 0
    if t<b(1):
        dark=0.3
        txt(d,(540,390),'TODA BARRA DE PRAÇA',fM)
        txt(d,(540,475),'TEM ESSES TIPOS',fM)
        txt(d,(540,575),'SÓ UM SAI MAIS FORTE',F(70),fill=YEL,sw=9)
    a,bb=L(1)
    if a<=t<bb:
        e=t-a; tag(d,370,1,'O DA ACADEMIA')
        if e>2.0:
            check(d,250,1110,56);txt(d,(300,1110),'SUPINO PESADO',F(54,900),sw=7,anchor='lm',maxw=560)
        if e>4.4:
            cross(d,250,1210,52);txt(d,(300,1210),'BARRA: 0',F(54,900),fill=RED,sw=7,anchor='lm',maxw=560)
    a,bb=L(2)
    if a<=t<bb:
        dark=0.35;e=t-a
        txt(d,(540,380),'FORÇA É',fM);txt(d,(540,470),'ESPECÍFICA',fT,fill=YEL,sw=10)
        if e>1.6: txt(d,(540,1180),'QUER BARRA? TREINA BARRA.',F(54,900),sw=7)
    a,bb=L(3)
    if a<=t<bb:
        e=t-a; tag(d,370,2,'O DO CELULAR')
        if e>1.4:
            mins=min(10,int(10*ease((e-1.4)/2.2)))
            txt(d,(540,560),'DESCANSO',fS)
            txt(d,(540,660),f'{mins:02d}:00',F(120),fill=RED if mins>=10 else 'white',sw=10)
    a,bb=L(4)
    if a<=t<bb:
        dark=0.6;blur=1;e=t-a
        txt(d,(540,360),'ESTUDO · 2016',fM,fill=YEL);txt(d,(540,440),'Schoenfeld e colaboradores',fs,sw=5)
        base=1060;hmax=380
        if e>3.0:
            h1=int(hmax*0.55*ease((e-3.0)/1.0)); h2=int(hmax*ease((e-3.6)/1.2))
            d.rectangle((250,base-h1,420,base),fill=(150,150,150),outline='black',width=6)
            if h2>0: d.rectangle((660,base-h2,830,base),fill=GREEN,outline='black',width=6)
            d.line((190,base,890,base),fill='black',width=8);d.line((190,base,890,base),fill='white',width=4)
            txt(d,(335,base+55),'1 MIN',F(52),sw=7);txt(d,(745,base+55),'3 MIN',F(52),fill=GREEN,sw=7)
            txt(d,(540,base+125),'de descanso entre as séries',fs,sw=5)
            if e>5.2: txt(d,(745,base-h2-50),'MAIS FORÇA',F(48),fill=GREEN,sw=7,maxw=400)
    a,bb=L(5)
    if a<=t<bb:
        dark=0.45;e=t-a
        txt(d,(330,600),'3 MIN',F(100),fill=GREEN,sw=9);txt(d,(540,600),'≠',F(110),fill=RED,sw=9);txt(d,(760,600),'10 MIN',F(100),fill=RED,sw=9)
    a,bb=L(6)
    if a<=t<bb:
        e=t-a; tag(d,370,3,'O DO DOMINGO')
        days=['SEG','TER','QUA','QUI','SEX','SÁB','DOM']
        for j,dd in enumerate(days):
            if e>0.3+j*0.12:
                x=150+j*130; y=520
                on=dd=='DOM'
                d.rounded_rectangle((x-56,y-44,x+56,y+44),16,fill=GREEN if on else (40,40,40),outline='black',width=5)
                d.text((x,y),dd,font=F(34),fill='black' if on else (200,200,200),anchor='mm')
    a,bb=L(7)
    if a<=t<bb:
        dark=0.6;blur=1;e=t-a
        txt(d,(540,360),'META-ANÁLISE · 2016',fM,fill=YEL);txt(d,(540,440),'Schoenfeld, Ogborn e Krieger',fs,sw=5)
        base=1060;hmax=380
        if e>2.6:
            h1=int(hmax*0.6*ease((e-2.6)/0.9)); h2=int(hmax*ease((e-3.1)/1.1))
            d.rectangle((250,base-h1,420,base),fill=(150,150,150),outline='black',width=6)
            if h2>0: d.rectangle((660,base-h2,830,base),fill=GREEN,outline='black',width=6)
            d.line((190,base,890,base),fill='black',width=8);d.line((190,base,890,base),fill='white',width=4)
            txt(d,(335,base+55),'1x',F(60),sw=7);txt(d,(745,base+55),'2x',F(60),fill=GREEN,sw=7)
            txt(d,(540,base+125),'o mesmo músculo por semana',fs,sw=5)
            if e>4.3: txt(d,(745,base-h2-50),'MAIS MÚSCULO',F(46),fill=GREEN,sw=7,maxw=420)
    a,bb=L(8)
    if a<=t<bb:
        dark=0.25;e=t-a
        items=[('3x POR SEMANA',0.25),('DESCANSO CERTO',0.5),('REPETIÇÃO COMPLETA',0.72)]
        for j,(s,fr) in enumerate(items):
            if e>fr*(bb-a)-0.2:
                y=300+j*90; check(d,215,y,52); txt(d,(265,y),s,F(54,900),sw=7,anchor='lm',maxw=600)
    a,bb=L(9)
    if a<=t<bb:
        e=t-a;capy=1240
        for j,fimg in enumerate(FACES):
            s=ease((e-j*0.15)/0.3)
            if s>0:
                f2=fimg.resize((max(1,int(fimg.width*s)),max(1,int(fimg.height*s))))
                cx=270+j*270; im.alpha_composite(f2,(cx-f2.width//2,1480-f2.height//2))
    for (ca,cb,s) in caps:
        if ca<=t<cb: txt(d,(540,capy),s.upper().replace('…',''),fc,sw=9)
    # CTA (linha 10): título; faltando 4 s canto semitransparente; faltando 2 s centro forte; app sempre sobreposto (nunca tela cheia)
    a10=L(10)[0];rem=T-t
    if t>=a10 and rem>4.3:
        dark=max(dark,0.4);e=t-a10
        txt(d,(540,330),'QUER SER ESSE CARA?',fM,fill=YEL)
        txt(d,(540,430),'COMENTA "TREINO"',F(84),sw=9)
        fr=appf(e).resize((300,int(ah*300/430))).convert('RGBA');fr.putalpha(150)
        im.alpha_composite(fr,(390,560))
    if rem<=4.3:
        if rem>2.0:
            dark=max(dark,0.2)
            ct=Image.new('RGBA',(W,H),(0,0,0,0));cd=ImageDraw.Draw(ct)
            txt(cd,(160,1060),'Comenta',F(50,800),sw=6,anchor='lm');txt(cd,(160,1125),'"TREINO"',F(66),fill=YEL,sw=7,anchor='lm')
            txt(cd,(160,1185),'que te envio o link do meu',F(32,700),sw=5,anchor='lm')
            txt(cd,(160,1225),'aplicativo personalizado',F(32,700),sw=5,anchor='lm')
            ct.putalpha(Image.eval(ct.getchannel('A'),lambda v:int(v*0.6)));im.alpha_composite(ct)
            fr=appf(4.3-rem).resize((300,int(ah*300/430))).convert('RGBA');fr.putalpha(115)
            im.alpha_composite(fr,(1080-150-300,760))
        else:
            dark=max(dark,0.55)
            txt(d,(540,320),'Comenta',F(66,800));txt(d,(540,425),'"TREINO"',F(116),fill=YEL,sw=10)
            txt(d,(540,520),'que te envio o link do meu',F(40,800),sw=5)
            txt(d,(540,575),'aplicativo personalizado',F(40,800),sw=5,fill=GREEN)
            fr=appf(4.3-rem).convert('RGBA')
            m=Image.new('L',fr.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,fr.size[0]-1,fr.size[1]-1),28,fill=255);fr.putalpha(m)
            sc=min(1,620/fr.size[1]);fr=fr.resize((int(fr.size[0]*sc),int(fr.size[1]*sc)))
            im.alpha_composite(fr,((W-fr.size[0])//2,650))
    return im,dark,blur
def frame_at(bg,t):
    ov,dark,blur=overlay(t)
    if blur: bg=bg.resize((270,480)).filter(ImageFilter.GaussianBlur(3)).resize((W,H))
    if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
    bg=bg.convert('RGBA');bg.alpha_composite(ov);return bg.convert('RGB')
if ONLY_FRAMES:
    os.makedirs('chk',exist_ok=True)
    for tt in [float(x) for x in sys.argv[1:]]:
        bgf=subprocess.check_output(['ffmpeg','-v','error','-ss',str(tt),'-i','bg.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        frame_at(Image.frombytes('RGB',(W,H),bgf[:W*H*3]),tt).save(f'chk/f_{tt:05.2f}.jpg',quality=85)
    sys.exit()
rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL56.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    bb=rd.stdout.read(W*H*3)
    if len(bb)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),bb),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
