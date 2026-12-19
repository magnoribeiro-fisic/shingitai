import json, subprocess, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir('/home/claude/r49')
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
# ---------- áudio
inputs=[];flt=[]
for i,(a,b) in enumerate(segs):
    inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
n=len(segs)
inputs+=['-i','/home/claude/mus/action.mp3']
flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# ---------- fundo (sem cortes no meio de rep; 'antes' em P&B; todos os atuais sem blusa + short branco)
B=[('umbraco',0.0,segs[1][0]-0.07,''),            # gancho: barra com um braço
   ('antigo',0.0,segs[3][0]-segs[1][0],'gray'),   # antes (P&B)
   ('costas',0.0,segs[5][0]-segs[3][0],''),       # etapas (bonecos por cima)
   ('prancha',0.0,8.0,''),                        # estudo + 3 treinos
   ('costas',0.0,segs[8][0]-segs[5][0]-8.0,'flipblur'),  # 66 dias (escurecido)
   ('costas',0.0,segs[9][0]-segs[8][0],'blur'),   # app (fundo desfocado)
   ('depois',0.0,segs[10][0]-segs[9][0],'photo'), # depois = só foto
   ('front_palma',0.2,None,'')]                    # CTA
parts=[];acc=0
for k,(nm,a,d,mode) in enumerate(B):
    if d is None: d=T-acc
    o=f'bg{k}.mp4'
    vf='scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'
    if mode=='gray': vf+=',hue=s=0,eq=contrast=1.1'
    if mode=='flipblur': vf+=',hflip,gblur=sigma=6'
    if mode=='blur': vf+=',gblur=sigma=18'
    if mode=='photo':
        subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-t',str(d),'-i',f'raw/{nm}','-vf',vf+f",zoompan=z='1+0.0015*on':d=1:s=1080x1920:fps={FPS},setsar=1",'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o],check=True)
    else:
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(d),'-i',f'raw/{nm}','-an','-vf',vf+f',fps={FPS},setsar=1','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o],check=True)
    parts.append(o);acc+=d
open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-c','copy','bg.mp4'],check=True)
# ---------- gravações do app
def load_frames(path,w):
    pr=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',path]).decode().strip().split(',')
    h=int(round(int(pr[1])*w/int(pr[0])/2)*2)
    p=subprocess.Popen(['ffmpeg','-v','error','-i',path,'-vf',f'fps={FPS},scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    fr=[]
    while True:
        b=p.stdout.read(w*h*3)
        if len(b)<w*h*3: break
        fr.append(Image.frombytes('RGB',(w,h),b))
    return fr
def rounded(fr,r=30,border=6):
    fr=fr.convert('RGBA');m=Image.new('L',fr.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,fr.size[0]-1,fr.size[1]-1),r,fill=255)
    out=Image.new('RGBA',(fr.size[0]+2*border,fr.size[1]+2*border),(0,0,0,0))
    ImageDraw.Draw(out).rounded_rectangle((0,0,out.size[0]-1,out.size[1]-1),r+border,fill=(255,255,255,255))
    fr.putalpha(m);out.alpha_composite(fr,(border,border));return out
app_ini=load_frames('raw/app_ini',470)
app_abd=load_frames('raw/app_abd',430)
# ---------- bonecos
bon={k:Image.open(f'bon/{k}.png').convert('RGBA') for k in ['barra-pronada-militar-a','barra-pronada-militar-b','australiana-pronada-militar-a','australiana-pronada-militar-b']}
def bsize(im,h):
    return im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
BAR_A=bsize(bon['barra-pronada-militar-a'],770);BAR_B=bsize(bon['barra-pronada-militar-b'],770)
AUS_A=bsize(bon['australiana-pronada-militar-a'],680);AUS_B=bsize(bon['australiana-pronada-militar-b'],680)
def mix(a,b,x):
    x=max(0,min(1,x))
    if x<=0: return a
    if x>=1: return b
    return Image.blend(a,b,x)
# ---------- texto
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60);GREY=(150,150,150)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
caps=[]
for i,(s,(a,b)) in enumerate(zip(lines,segs)):
    if i in (8,10): continue   # app e CTA sem legenda corrida
    ws=s.split();chunks=[];cur=[]
    for w in ws:
        if cur and (len(' '.join(cur+[w]))>15 or len(cur)>=3): chunks.append(cur);cur=[]
        cur.append(w)
    chunks.append(cur)
    tot=sum(len(' '.join(c))+2 for c in chunks);tt=a
    for c in chunks:
        d=(b-a)*(len(' '.join(c))+2)/tot;caps.append((tt,tt+d,' '.join(c)));tt+=d
fc=F(76);fT=F(110);fM=F(68);fS=F(52,800);fB=F(150);fX=F(40,700)
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0
    if t<4.4:   # gancho já no quadro 0
        dark=0.2
        txt(d,(540,380),'NÃO CONSEGUE FAZER',fM);txt(d,(540,500),'NENHUMA BARRA?',fT,fill=YEL)
        txt(d,(540,620),'O PROBLEMA É O CAMINHO',fS)
    a,b=L(1)
    if a<=t<b:
        if t>a+1.6: txt(d,(540,440),'E NÃO SOBE',fT,fill=RED)
    a,b=L(2)
    if a<=t<b:
        txt(d,(540,400),'EU, NO COMEÇO',fM,fill=YEL);txt(d,(540,490),'0 BARRAS · 0 FLEXÕES',fS)
    a,b=L(3)
    if a<=t<b:
        dark=0.62;txt(d,(540,330),'ETAPA 1',fS,fill=YEL);txt(d,(540,410),'BARRA AUSTRALIANA',fM)
        if t>a+1.6:
            ph=((t-a-1.6)%2.2)/2.2   # sobe e desce: A(braço esticado) -> B(peito na barra) -> A
            x=ease(ph*2) if ph<0.5 else 1-ease((ph-0.5)*2)
            bo=mix(AUS_A,AUS_B,x);im.alpha_composite(bo,((W-bo.width)//2,500))
            txt(d,(540,1220),'pé no chão',fX,sw=5)
    a,b=L(4);sw_t=a+2.5
    if a<=t<b:
        dark=0.62
        if t<sw_t:
            txt(d,(540,330),'ETAPA 2',fS,fill=YEL);txt(d,(540,410),'SEGURAR LÁ EM CIMA',fM)
            im.alpha_composite(BAR_B,((W-BAR_B.width)//2,460))
            sec=int(t-a)+1;txt(d,(540,1262),f'ISOMETRIA · {sec}s',fX,sw=5,fill=GREEN)
        else:
            txt(d,(540,330),'ETAPA 3',fS,fill=YEL);txt(d,(540,410),'DESCER DEVAGAR',fM)
            x=(t-sw_t-0.2)/2.8
            bo=mix(BAR_B,BAR_A,x);im.alpha_composite(bo,((W-bo.width)//2,460))
            cnt=max(1,5-int((t-sw_t)/0.62));txt(d,(540,1262),'NEGATIVA · até o braço esticar' if x>=1 else f'NEGATIVA · {cnt}',fX,sw=5,fill=GREEN)
    a,b=L(5)
    if a<=t<b:
        dark=0.55;txt(d,(540,330),'META-ANÁLISE 2009',fM,fill=YEL);txt(d,(540,400),'Roig e colaboradores · Br J Sports Med',F(36,700),sw=5)
        e=ease((t-a-1.2)/0.8)
        txt(d,(540,520),'GANHO DE FORÇA',F(46,800),sw=5)
        txt(d,(230,610),'SÓ SUBIDA',F(40,800),sw=5,anchor='lm');d.rectangle((230,640,230+int(330*e),700),fill=GREY,outline='black',width=5)
        txt(d,(230,770),'COM A DESCIDA',F(40,800),sw=5,anchor='lm');d.rectangle((230,800,230+int(560*e),860),fill=GREEN,outline='black',width=5)
        if t>a+2.6: txt(d,(540,950),'DESCER DEVAGAR CONSTRÓI FORÇA',F(42,800),sw=5,fill=GREEN)
    a,b=L(6)
    if a<=t<b:
        dark=0.5;txt(d,(540,350),'COMEÇO COM',fS);txt(d,(540,450),'3 TREINOS POR SEMANA',fM,fill=YEL)
        days=['S','T','Q','Q','S','S','D'];on={0,2,4}
        for j,s in enumerate(days):
            x=215+j*108;y=590;act=j in on and t>a+0.5+0.35*[0,2,4].index(j) if j in on else False
            d.ellipse((x-44,y-44,x+44,y+44),fill=(GREEN if act else (55,55,55)),outline='black',width=6)
            txt(d,(x,y),s,F(44),sw=0 if act else 4,fill='black' if act else 'white')
    a,b=L(7)
    if a<=t<b:
        dark=0.45;e=ease((t-a-0.4)/3.0)
        txt(d,(540,420),f'{int(round(66*e))}',fB,fill=GREEN,sw=10);txt(d,(540,540),'DIAS',fM)
        txt(d,(540,640),'PRA VIRAR HÁBITO',fS);txt(d,(540,710),'Lally e colaboradores, 2010 · Londres',F(36,700),sw=5)
        if t>a+3.6: txt(d,(540,820),'CONSTÂNCIA PRIMEIRO',fS,fill=YEL)
    a,b=L(8)
    if a<=t<b+0.12:
        dark=0.35;txt(d,(540,300),'METODOLOGIA SHIN GI TAI',F(58),fill=YEL);txt(d,(540,370),'no aplicativo personalizado',F(44,800),sw=6)
        fr=app_ini[min(int((t-a)*FPS),len(app_ini)-1)]
        fr=rounded(fr.crop((0,0,fr.width,min(fr.height,880))))
        im.alpha_composite(fr,((W-fr.width)//2,440))
    a,b=L(9)
    if a<=t<b+0.12:
        txt(d,(540,1380),'DO ZERO',fM);txt(d,(540,1480),'PRA ISSO',fT,fill=YEL)
    if t<L(8)[0]:
        for (ca,cb,s) in caps:
            if ca<=t<cb: txt(d,(540,1330),s.upper().replace('…',''),fc,sw=9)
    # ---------- CTA: faltando 4 s canto semitransparente / faltando 2 s centro forte
    rem=T-t
    if rem<=4.4:
        if rem>2.0:
            dark=max(dark,0.15)
            ct=Image.new('RGBA',(W,H),(0,0,0,0));cd=ImageDraw.Draw(ct)
            txt(cd,(160,1080),'Comenta',F(50,800),sw=6,anchor='lm');txt(cd,(160,1145),'"TREINO"',F(66),fill=YEL,sw=7,anchor='lm')
            txt(cd,(160,1205),'que te envio o link do meu',F(34,700),sw=5,anchor='lm');txt(cd,(160,1245),'aplicativo personalizado',F(34,700),sw=5,anchor='lm')
            ct.putalpha(Image.eval(ct.getchannel('A'),lambda v:int(v*0.62)));im.alpha_composite(ct)
            fr=app_abd[min(int((4.4-rem)*FPS),len(app_abd)-1)]
            fr=rounded(fr.resize((260,int(fr.height*260/fr.width))),r=22,border=4)
            fr.putalpha(Image.eval(fr.getchannel('A'),lambda v:int(v*0.5)));im.alpha_composite(fr,(1080-160-fr.width,900))
        else:
            dark=max(dark,0.5)
            txt(d,(540,330),'Comenta',F(70,800));txt(d,(540,440),'"TREINO"',F(120),fill=YEL,sw=10)
            txt(d,(540,540),'que te envio o link do meu',F(46,700),sw=6);txt(d,(540,600),'aplicativo personalizado',F(46,800),sw=6,fill=GREEN)
            fr=app_abd[min(int((4.4-rem)*FPS),len(app_abd)-1)]
            sc=600/fr.height;fr=rounded(fr.resize((int(fr.width*sc),600)),r=28,border=5)
            im.alpha_composite(fr,((W-fr.width)//2,680))
    return im,dark
if __name__=='__main__':
    import sys
    if len(sys.argv)>1:   # só quadros de conferência
        for ts in sys.argv[1:]:
            t=float(ts);fi=int(t*FPS)
            bg=Image.open(subprocess.Popen(['ffmpeg','-v','error','-ss',str(t),'-i','bg.mp4','-frames:v','1','-f','image2pipe','-vcodec','png','-'],stdout=subprocess.PIPE).stdout)
            ov,dark=overlay(t);bg=bg.convert('RGB')
            if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
            bg=bg.convert('RGBA');bg.alpha_composite(ov);bg.convert('RGB').save(f'chk/q_{t:05.2f}.jpg',quality=85)
        sys.exit()
    rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','3.2M','-bufsize','6M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','reel49.mp4'],stdin=subprocess.PIPE)
    fi=0
    while True:
        b=rd.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        t=fi/FPS;bg=Image.frombytes('RGB',(W,H),b)
        ov,dark=overlay(t)
        if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
        bg=bg.convert('RGBA');bg.alpha_composite(ov);wr.stdin.write(bg.convert('RGB').tobytes());fi+=1
    wr.stdin.close();wr.wait();print('frames',fi)
