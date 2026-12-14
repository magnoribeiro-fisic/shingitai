import json, subprocess, os, math, sys
from PIL import Image, ImageDraw, ImageFont
# Reel 50 (14/12/2026, segunda, VIRALIZAR VISUALIZAÇÃO): "Flexão constrói o mesmo peito que o supino"
# Base: render_reel48_flexoes_coracao.py. Trabalha em /home/claude/r50 (linhas.json, voz/lNN.wav, raw/*.mov, raw/app_abd.mp4)
os.chdir('/home/claude/r50')
W,H,FPS=1080,1920,30
FONT='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def F(sz,w=900):
    f=ImageFont.truetype(FONT,sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    f._w=w
    return f
lines=json.load(open('linhas.json'))
ATEMPO=1.08; GAP=0.14
segs=[];t=0.05
for i,_ in enumerate(lines):
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'voz/l{i:02d}.wav']))/ATEMPO
    segs.append((t,t+d)); t+=d+GAP
T=round(segs[-1][1]+0.6,2); print('duracao',T)
ONLY_FRAMES=len(sys.argv)>1
if not ONLY_FRAMES:
    inputs=[];flt=[]
    for i,(a,b) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-i','/home/claude/mus/freepd.com/Beat One.mp3']
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# --- fundo: todos regata preta + short branco, parque; clipes inteiros (sem cortar no meio da repetição), sem carga
plan=[('umbraco',0,4.6,''),('negativa',0,7.67,''),('falha',0,2.69,''),('umbraco',33.0,38.5,''),('umbraco',4.6,33.0,''),('negativa',0,7.67,',hflip')]
if not os.path.exists('bg.mp4') or not ONLY_FRAMES:
    parts=[];acc=0
    for k,(nm,a,b,ex) in enumerate(plan):
        d=min(b-a,T-acc)
        if d<=0: break
        o=f'bg{k}.mp4'
        vf=f'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},setsar=1{ex}'
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(d),'-i',f'raw/{nm}.mov','-an','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16',o],check=True)
        parts.append(o);acc+=d
    open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-c','copy','bg.mp4'],check=True)
    print('fundo',acc)
# --- gravação do app (CTA, nunca em tela cheia)
app=[]
probe=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0','raw/app_abd.mp4']).decode().strip().split(',')
aw=430;ah=int(round(int(probe[1])*430/int(probe[0])/2)*2)
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app_abd.mp4','-vf',f'fps={FPS},scale={aw}:{ah}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
while True:
    b=p.stdout.read(aw*ah*3)
    if len(b)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),b))
def appf(e):  # app em loop
    return app[int(e*FPS)%len(app)]
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60);BLUE=(80,170,255)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def arrow_up(d,cx,base,h,c):
    w=46
    d.rectangle((cx-w*0.35,base-h+60,cx+w*0.35,base),fill=c,outline='black',width=5)
    d.polygon([(cx-w,base-h+64),(cx+w,base-h+64),(cx,base-h)],fill=c,outline='black',width=5)
def check(d,x,y,s,c=GREEN):
    d.line([(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)],fill='black',width=int(s*0.34),joint='curve')
    d.line([(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)],fill=c,width=int(s*0.2),joint='curve')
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
fc=F(76);fT=F(110);fM=F(68);fS=F(52,800);fs=F(40,700)
L=lambda i:segs[i]
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0
    # 0 — gancho já no quadro 0 (some em 4,4 s)
    if t<4.4:
        dark=0.3
        txt(d,(540,430),'FLEXÃO',fT)
        txt(d,(540,540),'CONSTRÓI O MESMO',fM)
        txt(d,(540,625),'PEITO QUE O',fM)
        txt(d,(540,740),'SUPINO',F(120),fill=YEL,sw=10)
    a,b=L(1)
    if a<=t<b:
        dark=0.5;e=t-a
        txt(d,(540,360),'JAPÃO',fT,fill=YEL);txt(d,(540,450),'Kikuchi e Nakazato · 2017',fs,sw=5)
        if e>2.4:
            s=ease((e-2.4)/0.4)
            txt(d,(300,620),'GRUPO 1',F(44,800),sw=6);txt(d,(300,700),'SUPINO',F(int(40+30*s)),fill=BLUE)
            txt(d,(780,620),'GRUPO 2',F(44,800),sw=6);txt(d,(780,700),'FLEXÃO',F(int(40+30*s)),fill=GREEN)
            txt(d,(540,700),'×',F(70),sw=6)
    a,b=L(2)
    if a<=t<b:
        dark=0.5;e=t-a
        items=['MESMA CARGA','3 SÉRIES ATÉ A FALHA','2x POR SEMANA','8 SEMANAS']
        for j,s in enumerate(items):
            if e>0.1+j*1.0:
                y=380+j*95
                check(d,190,y,58)
                txt(d,(250,y),s,F(56,900),sw=7,anchor='lm',maxw=640)
    a,b=L(3)
    if a<=t<b:
        dark=0.6;e=t-a
        txt(d,(540,330),'CRESCIMENTO DO PEITO',fS,fill=YEL)
        e3=ease((e-0.4)/1.6)
        base=1040;hmax=400
        h1=int(hmax*e3); h2=int(hmax*18.3/19.4*ease((e-1.8)/1.6))
        d.rectangle((230,base-h1,410,base),fill=BLUE,outline='black',width=6)
        if h2>0: d.rectangle((670,base-h2,850,base),fill=GREEN,outline='black',width=6)
        d.line((180,base,900,base),fill='black',width=8);d.line((180,base,900,base),fill='white',width=4)
        txt(d,(320,base+50),'SUPINO',F(46,900),sw=6);txt(d,(760,base+50),'FLEXÃO',F(46,900),sw=6)
        if e>1.2: txt(d,(320,base-h1-50),f'+{min(19,int(19*ease((e-1.2)/0.8)))}%',F(64),sw=7)
        if e>2.6: txt(d,(760,base-h2-50),f'+{min(18,int(18*ease((e-2.6)/0.8)))}%',F(64),fill=GREEN,sw=7)
        if e>4.2: txt(d,(540,1170),'PRATICAMENTE IGUAL',fM,fill=YEL)
    a,b=L(4)
    if a<=t<b:
        dark=0.55;e=t-a
        txt(d,(540,360),'FORÇA NO SUPINO',fM,fill=YEL)
        base=900
        h=int(300*ease((e-0.5)/1.0))
        if h>70: arrow_up(d,320,base,h,BLUE)
        h2=int(300*ease((e-1.4)/1.0))
        if h2>70: arrow_up(d,760,base,h2,GREEN)
        txt(d,(320,base+50),'SUPINO',F(46,900),sw=6);txt(d,(760,base+50),'SÓ FLEXÃO',F(46,900),sw=6)
        if e>2.2: txt(d,(540,470),'SUBIU NOS DOIS',fS)
    a,b=L(5)
    if a<=t<b:
        dark=0.5;e=t-a
        txt(d,(540,360),'ESPANHA · 2015',fM,fill=YEL);txt(d,(540,440),'Calatayud e colaboradores',fs,sw=5)
        if e>1.0: txt(d,(540,540),'QUEM JÁ TREINAVA',fS)
        if e>3.6:
            txt(d,(540,680),'MESMO ESFORÇO',fM)
            txt(d,(540,770),'=',F(80),sw=7)
            txt(d,(540,860),'MESMO GANHO DE FORÇA',fM,fill=GREEN)
    a,b=L(6)
    if a<=t<b:
        dark=0.45;e=t-a
        txt(d,(540,420),'ANILHA',fM,fill=BLUE);txt(d,(540,505),'OU',fS);txt(d,(540,590),'PESO DO CORPO?',fM,fill=GREEN)
        if e>2.1:
            txt(d,(540,760),'O MÚSCULO SÓ',fM);txt(d,(540,845),'SENTE O ESFORÇO',fM,fill=YEL)
    a,b=L(7)
    if a<=t<b:
        dark=0.45;e=t-a;dur=b-a
        txt(d,(540,330),'FICOU FÁCIL?',fM)
        txt(d,(540,410),'MUDA A VARIAÇÃO',fS,fill=YEL)
        steps=[('PÉ ELEVADO',0.57),('MÃO FECHADA',0.651),('ARQUEIRO',0.738),('UM BRAÇO SÓ',0.919)]
        for j,(s,fr) in enumerate(steps):
            if e>fr*dur-0.15:
                y=1010-j*130; x0=150+j*70
                pop=ease((e-fr*dur+0.15)/0.3)
                col=[(255,255,255),(255,240,150),(255,214,0),(70,235,110)][j]
                d.rounded_rectangle((x0,y-48,x0+90,y+48),18,fill=col,outline='black',width=6)
                d.text((x0+45,y),str(j+1),font=F(56),fill='black',anchor='mm')
                txt(d,(x0+115,y),s,F(int(40+12*pop),900),sw=7,anchor='lm',maxw=930-x0-115)
    a,b=L(8)
    if a<=t<b:
        dark=0.45;e=t-a
        txt(d,(540,420),'MAIS PESADO',fT,fill=YEL)
        txt(d,(540,540),'SEM SAIR DO CHÃO',fM)
        n=int(1+3*ease((e-0.2)/1.8))
        for j in range(4):
            c=GREEN if j<n else (80,80,80)
            d.rounded_rectangle((300+j*125,760-j*40,400+j*125,800),14,fill=c,outline='black',width=5)
    for (ca,cb,s) in caps:
        if ca<=t<cb: txt(d,(540,1300),s.upper().replace('…',''),fc,sw=9)
    # CTA (linha 9): título; faltando 4 s canto semitransparente; faltando 2 s centro forte; app sempre sobreposto (nunca tela cheia)
    a9=L(9)[0];rem=T-t
    if t>=a9 and rem>4.3:
        dark=max(dark,0.4);e=t-a9
        txt(d,(540,400),'COMENTA "TREINO"',F(92),fill=YEL,sw=9)
        txt(d,(540,500),'e receba o link do meu',fS)
        txt(d,(540,565),'APLICATIVO PERSONALIZADO',fS,fill=GREEN)
        fr=appf(e).resize((300,int(ah*300/430))).convert('RGBA');fr.putalpha(150)
        im.alpha_composite(fr,(390,660))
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
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL50.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    b=rd.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),b),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
