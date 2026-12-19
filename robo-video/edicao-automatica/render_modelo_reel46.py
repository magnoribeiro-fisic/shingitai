import json, subprocess, numpy as np, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir('/home/claude/r46')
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
# --- narração montada
segs=[];t=0.05
for i,_ in enumerate(lines):
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'voz/l{i:02d}.wav']))/ATEMPO
    segs.append((t,t+d)); t+=d+GAP
T=round(segs[-1][1]+0.6,2); print('duracao',T)
inputs=[];flt=[]
for i,(a,b) in enumerate(segs):
    inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
n=len(segs)
inputs+=['-i','/home/claude/mus/freepd.com/Beat One.mp3']
flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
flt.append(f'[{n}]atrim=0:{T},volume=0.11,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# --- fundo: clipes sem cortes no meio da rep, todos sem blusa
pool=[('mod1',0,2.9),('cot3',0,4.3),('cot5',0,1.6),('mod5',0,3.6),('cot4',0,3.5),('cot6',0,1.75),('cot7',0,1.76),('cot1',0,2.1),('mod1',2.9,6.6),('cot3',0,4.3),('mod5',0,3.6),('cot4',0,3.5),('cot5',0,1.6),('cot6',0,1.75),('mod1',0,6.6),('cot7',0,1.76),('cot3',0,4.3)]
parts=[];acc=0;k=0
while acc<T:
    nm,a,b=pool[k%len(pool)];d=min(b-a,T-acc);mir=(k>=len(pool))
    o=f'bg{k}.mp4'
    vf='scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'+(',hflip' if mir else '')+f',fps={FPS},setsar=1'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(d),'-i',f'raw/{nm}.mov','-an','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16',o],check=True)
    parts.append(o);acc+=d;k+=1
open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-c','copy','bg.mp4'],check=True)
# --- app (CTA)
app=[]
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app_abd.mp4','-vf',f'fps={FPS},scale=430:-2','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
aw=430;ah=None
probe=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0','raw/app_abd.mp4']).decode().strip().split(',')
ah=int(round(int(probe[1])*430/int(probe[0])/2)*2)
while True:
    b=p.stdout.read(aw*ah*3)
    if len(b)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),b))
# --- helpers de texto
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
# legendas palavra-chave por blocos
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
fc=F(76);fT=F(110);fM=F(68);fS=F(52,800);fB=F(150)
L=lambda i:segs[i]
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0
    if t<3.6:  # gancho já no quadro 0
        txt(d,(540,400),'QUER FAZER',fT);txt(d,(540,530),'MAIS BARRA?',fT,fill=YEL)
        txt(d,(540,650),'PARE ANTES DE TRAVAR',fS)
    a2,b3=L(2)[0],L(3)[1]
    if a2<=t<b3:
        dark=0.55;e=ease((t-a2)/0.4)
        txt(d,(540,330),'META-ANÁLISE 2022',fM,fill=YEL);txt(d,(540,400),'Grgic e colaboradores',F(40,700),sw=5)
        txt(d,(330,520),'ATÉ A',fS);txt(d,(330,580),'FALHA',fS,fill=RED);txt(d,(750,520),'PARAR',fS);txt(d,(750,580),'ANTES',fS,fill=GREEN)
        if t>=L(3)[0]:
            e3=ease((t-L(3)[0])/0.6)
            txt(d,(540,690),'GANHO DE FORÇA',F(44,800),sw=5)
            for x,c in ((330,RED),(750,GREEN)):
                d.rectangle((x-150,730,x-150+int(300*e3*0.97),780),fill=c,outline='black',width=5)
            txt(d,(540,760),'≈',F(64),sw=6)
            if t>=L(3)[0]+2.6:
                e4=ease((t-L(3)[0]-2.6)/0.6)
                txt(d,(540,850),'RECUPERAÇÃO',F(44,800),sw=5)
                d.rectangle((180,890,180+int(300*e4*0.35),940),fill=RED,outline='black',width=5)
                d.rectangle((600,890,600+int(300*e4),940),fill=GREEN,outline='black',width=5)
                txt(d,(330,985),'mais lenta',F(40,800),sw=5);txt(d,(750,985),'mais rápida',F(40,800),sw=5)
    a,b=L(4)
    if a<=t<b:
        dark=0.35;txt(d,(540,420),'PARE COM',fM);txt(d,(540,500),'1–2 NA RESERVA',fM,fill=GREEN)
        for j in range(8):
            x=190+j*100;on=t>a+0.3+j*0.28
            if j<6: d.ellipse((x-38,600,x+38,676),fill=(GREEN if on else (60,60,60)),outline='black',width=6)
            else: d.ellipse((x-38,600,x+38,676),outline=(YEL if on else (90,90,90)),width=8)
        if t>a+2.6: txt(d,(840,725),'RESERVA',F(40,800),fill=YEL,sw=5)
    a,b=L(5)
    if a<=t<b:
        dark=0.3;txt(d,(540,430),'MÁXIMO: 8',fB)
        if t>a+1.6:
            txt(d,(540,560),'↓',F(90),sw=6);txt(d,(540,690),'SÉRIES DE 5–6',fT,fill=GREEN)
    a,b=L(6)
    if a<=t<b:
        dark=0.3;txt(d,(540,430),'REPETIÇÃO LIMPA',fM,fill=GREEN);txt(d,(540,505),'= ENSINA O MOVIMENTO',fS)
        if t>a+2.8: txt(d,(540,620),'REPETIÇÃO FEIA',fM,fill=RED);txt(d,(540,695),'= ENSINA O ERRO',fS)
    a,b=L(7)
    if a<=t<b:
        dark=0.3;items=[('MENOS CANSAÇO','white'),('MAIS TREINOS NA SEMANA',YEL),('MAIS BARRAS',GREEN)]
        for j,(s,c) in enumerate(items):
            if t>a+j*1.6:
                txt(d,(540,400+j*140),s,fM if j<2 else fT,fill=c)
                if j<2 and t>a+(j+1)*1.6: txt(d,(540,470+j*140),'↓',F(50),sw=5)
    a,b=L(8)
    if a<=t<b:
        dark=0.25;txt(d,(540,440),'FORÇA =',fM);txt(d,(540,540),'REPETIÇÕES BOAS',fM,fill=GREEN)
    for (ca,cb,s) in caps:
        if ca<=t<cb: txt(d,(540,1290),s.upper().replace('…',''),fc,sw=9)
    # CTA (faltando 4 s canto / faltando 2 s centro forte)
    rem=T-t
    if rem<=4.3:
        if rem>2.0:
            dark=max(dark,0.15);al=110
            ct=Image.new('RGBA',(W,H),(0,0,0,0));cd=ImageDraw.Draw(ct)
            txt(cd,(160,1080),'Comenta',F(50,800),sw=6,anchor='lm');txt(cd,(160,1145),'"TREINO"',F(66),fill=YEL,sw=7,anchor='lm')
            txt(cd,(160,1205),'e te envio o link do meu',F(34,700),sw=5,anchor='lm');txt(cd,(160,1245),'aplicativo personalizado',F(34,700),sw=5,anchor='lm')
            ct.putalpha(Image.eval(ct.getchannel('A'),lambda v:int(v*0.6)));im.alpha_composite(ct)
            fr=app[min(int((4.3-rem)*FPS),len(app)-1)].resize((300,int(ah*300/430)))
            fr=fr.convert('RGBA');fr.putalpha(115);im.alpha_composite(fr,(1080-150-300,880))
        else:
            dark=max(dark,0.5)
            txt(d,(540,330),'Comenta',F(70,800));txt(d,(540,440),'"TREINO"',F(120),fill=YEL,sw=10)
            txt(d,(540,540),'que te envio o link do meu',F(46,700),sw=6);txt(d,(540,600),'aplicativo personalizado',F(46,800),sw=6,fill=GREEN)
            fr=app[min(int((4.3-rem)*FPS),len(app)-1)].convert('RGBA')
            m=Image.new('L',fr.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,fr.size[0]-1,fr.size[1]-1),28,fill=255);fr.putalpha(m)
            sc=min(1,620/fr.size[1]);fr=fr.resize((int(fr.size[0]*sc),int(fr.size[1]*sc)))
            im.alpha_composite(fr,((W-fr.size[0])//2,690))
    return im,dark
rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL46.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    b=rd.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    t=fi/FPS;bg=Image.frombytes('RGB',(W,H),b)
    ov,dark=overlay(t)
    if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
    bg=bg.convert('RGBA');bg.alpha_composite(ov);wr.stdin.write(bg.convert('RGB').tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
