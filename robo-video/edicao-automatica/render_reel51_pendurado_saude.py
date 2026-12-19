"""Reel 51 — "E se o tempo pendurado na barra dissesse como está a sua saúde?" (18/12/2026, sexta, COMENTÁRIOS)
Base: render_reel48_flexoes_coracao.py. Trabalha em /home/claude/r51.
Fundo: bruto "Barra L city + barras (blusa preta)" (4K60, regata preta + short branco, céu aberto), contínuo e SEM cortes:
  A) 0–31,0 s levemente acelerado até o momento da fala "ficar pendurado"; B) pendurado 31,0–31,85 s em câmera lenta;
  C) 31,85–44,3 s em câmera lenta suave até o fim (o 60 fps segura bem).
Boneco 3D: pendurado (dead hang), pegada pronada na largura do ombro, de costas, ANTEBRAÇO (flexores) forte, resto sem cor.
Uso: python3 render_reel51_pendurado_saude.py            -> vídeo final REEL51.mp4
     python3 render_reel51_pendurado_saude.py 0 5.2 ...  -> só quadros de conferência em chk/
"""
import json, subprocess, os, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir('/home/claude/r51')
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
# ---------- áudio
if not ONLY_FRAMES:
    inputs=[];flt=[]
    for i,(a,b) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-i','/home/claude/mus/freepd.com/Backbeat.mp3']
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# ---------- fundo (sem cortes: só muda a velocidade)
HANG_A,HANG_B,RAW_END=31.0,31.85,44.3
A_END=round(L(5)[0]+1.5,3)              # pendurado aparece quando a fala chega em "ficar pendurado"
SLOW=0.35; B_LEN=(HANG_B-HANG_A)/SLOW
C_SPEED=(RAW_END-HANG_B)/(T-A_END-B_LEN)
A_SPEED=HANG_A/A_END
print('velocidades',A_SPEED,SLOW,C_SPEED,'pendurado em',A_END,'até',A_END+B_LEN)
if not os.path.exists('bg.mp4'):
    # em 3 partes separadas (o 4K60 em filtro único estoura a memória)
    crop='crop=1700:3022:230:420,scale=1080:1920:flags=lanczos,setsar=1'
    parts=[(0,HANG_A,A_SPEED),(HANG_A,HANG_B,SLOW),(HANG_B,RAW_END,C_SPEED)]
    for k,(a,b,sp) in enumerate(parts):
        subprocess.run(['ffmpeg','-v','error','-y','-threads','2','-ss',str(a),'-t',str(b-a),'-i','raw/lcity.mov','-an',
                        '-vf',f'setpts=(PTS-STARTPTS)/{sp},{crop},fps={FPS}','-c:v','libx264','-preset','veryfast','-crf','15',f'bg{k}.mp4'],check=True)
    open('bg.txt','w').write(''.join(f"file 'bg{k}.mp4'\n" for k in range(3)))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-c','copy','bg.mp4'],check=True)
# ---------- app (CTA)
app=[]
probe=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0','raw/app_abd.mp4']).decode().strip().split(',')
aw=430;ah=int(round(int(probe[1])*430/int(probe[0])/2)*2)
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app_abd.mp4','-vf',f'fps={FPS},scale={aw}:{ah}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
while True:
    b=p.stdout.read(aw*ah*3)
    if len(b)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),b))
# ---------- boneco (sem cartão branco atrás)
def fit(im,h):
    return im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
BON=Image.open('boneco_pendurado_antebraco.png').convert('RGBA')
BON_M=fit(BON,700); BON_G=fit(BON,860)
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
def check(d,x,y,s,c=GREEN):
    d.line([(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)],fill='black',width=int(s*0.34),joint='curve')
    d.line([(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)],fill=c,width=int(s*0.2),joint='curve')
def put(im,b,cx,top,alpha=1.0):
    if alpha<1:
        b=b.copy();b.putalpha(b.getchannel('A').point(lambda v:int(v*alpha)))
    im.alpha_composite(b,(int(cx-b.width/2),int(top)))
def stopwatch(d,cx,cy,r,secs,col=YEL):
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline='black',width=int(r*0.30))
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline='white',width=int(r*0.16))
    d.rectangle((cx-r*0.18,cy-r*1.38,cx+r*0.18,cy-r*1.12),fill='white',outline='black',width=4)
    a=2*math.pi*(secs%60)/60-math.pi/2
    d.line((cx,cy,cx+r*0.72*math.cos(a),cy+r*0.72*math.sin(a)),fill='black',width=int(r*0.16))
    d.line((cx,cy,cx+r*0.72*math.cos(a),cy+r*0.72*math.sin(a)),fill=col,width=int(r*0.08))
    d.ellipse((cx-r*0.1,cy-r*0.1,cx+r*0.1,cy+r*0.1),fill=col,outline='black',width=3)
def arrow(d,x1,y1,x2,y2,c=RED,w=14):
    ang=math.atan2(y2-y1,x2-x1);hl=w*2.6
    p1=(x2-hl*math.cos(ang-0.5),y2-hl*math.sin(ang-0.5));p2=(x2-hl*math.cos(ang+0.5),y2-hl*math.sin(ang+0.5))
    d.line((x1,y1,x2,y2),fill='black',width=w+8);d.polygon([(x2+4*math.cos(ang),y2+4*math.sin(ang)),p1,p2],fill='black')
    d.line((x1,y1,x2,y2),fill=c,width=w);d.polygon([(x2,y2),p1,p2],fill=c)
# legendas em blocos (exceto a do CTA)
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
fc=F(76);fT=F(104);fM=F(68);fS=F(52,800)
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0;capy=1290
    # 0 — gancho já no quadro 0 (some em 4,6 s)
    if t<4.6:
        dark=0.25
        stopwatch(d,540,330,70,t*12)
        txt(d,(540,500),'E SE O TEMPO',fM)
        txt(d,(540,585),'PENDURADO NA BARRA',fM,fill=YEL)
        txt(d,(540,670),'DISSESSE COMO ESTÁ',fM)
        txt(d,(540,775),'SUA SAÚDE?',fT,fill=YEL)
    a,b=L(1)
    if a<=t<b:
        dark=0.5;e=t-a
        txt(d,(540,360),'THE LANCET',fT,fill=YEL);txt(d,(540,450),'Leong e colaboradores · 2015',F(40,700),sw=5)
        if e>1.2:
            n=int(140*ease((e-1.2)/2.2))
            txt(d,(540,580),f'{n} MIL PESSOAS',fM)
        if e>4.2: txt(d,(540,680),'17 PAÍSES',fM,fill=GREEN)
        if e>5.4: txt(d,(540,770),'FORÇA DA MÃO MEDIDA',F(44,800),sw=6)
    a,b=L(2)
    if a<=t<b:
        dark=0.6;e=t-a
        txt(d,(540,330),'A CADA',fS)
        txt(d,(540,425),'-5 KG NA PEGADA',fT,fill=YEL)
        if e>1.8:
            arrow(d,540,500,540,600)
            s=ease((e-1.8)/0.4)
            txt(d,(540,690),'+16%',F(int(80+70*s)),fill=RED,sw=10)
            txt(d,(540,800),'DE RISCO DE MORTE',fS)
    a,b=L(3)
    if a<=t<b:
        dark=0.6;e=t-a
        txt(d,(540,320),'PARA PREVER MORTE',fS);txt(d,(540,390),'DO CORAÇÃO',fS,fill=YEL)
        e3=ease((e-0.6)/0.9);base=900
        h1=int(330*e3);h2=int(230*e3)
        d.rectangle((230,base-h1,410,base),fill=GREEN,outline='black',width=6)
        d.rectangle((670,base-h2,850,base),fill=(150,150,150),outline='black',width=6)
        d.line((180,base,900,base),fill='black',width=8);d.line((180,base,900,base),fill='white',width=4)
        txt(d,(320,base+50),'FORÇA',F(46,900),sw=6);txt(d,(320,base+100),'DA MÃO',F(46,900),sw=6)
        txt(d,(760,base+50),'PRESSÃO',F(46,900),sw=6);txt(d,(760,base+100),'ARTERIAL',F(46,900),sw=6)
        if e>1.8: check(d,320,base-h1-60,70)
        capy=1330
    a,b=L(4)
    if a<=t<b:
        dark=0.4;e=t-a
        txt(d,(540,400),'ASSOCIAÇÃO',fM);txt(d,(540,480),'NÃO É PROMESSA',fS,fill=YEL)
        if e>2.4:
            txt(d,(540,620),'PEGADA FORTE',fM);txt(d,(540,705),'=',fM)
            txt(d,(540,790),'CORPO FORTE',fM,fill=GREEN)
    a,b=L(5)
    if a<=t<b:
        e=t-a
        txt(d,(540,330),'TREINO DE PEGADA',fS,fill=YEL)
        if t<A_END: txt(d,(540,420),'MAIS SIMPLES?',fM)
        else:
            txt(d,(540,420),'FICAR PENDURADO',fM)
        capy=1330
    a,b=L(6)
    if a<=t<b:
        dark=0.55;e=t-a
        put(im,BON_G,540,210,ease(e/0.3))
        # setas e rótulo no antebraço (o vermelho forte do boneco)
        bx=540-BON_G.width/2;sc=BON_G.height/BON.height
        fx_l=bx+95*sc;fx_r=bx+455*sc;fy=210+170*sc
        if e>0.4:
            pul=6*math.sin(e*7)
            arrow(d,fx_l-130,fy+150+pul,fx_l-25,fy+40+pul)
            arrow(d,fx_r+130,fy+150+pul,fx_r+25,fy+40+pul)
            txt(d,(540,1110),'ANTEBRAÇO',F(70),fill=RED,sw=9)
        items=['BRAÇO ESTICADO','OMBRO FIRME','ANTEBRAÇO SEGURA O PESO']
        for j,s in enumerate(items):
            if e>0.3+j*1.1:
                y=1200+j*72
                check(d,175,y,50)
                txt(d,(225,y),s,F(44,900),sw=6,anchor='lm',maxw=680)
        capy=None
    a,b=L(7)
    if a<=t<b:
        dark=0.45;e=t-a
        txt(d,(540,330),'EU COMECEI COM',fS)
        stopwatch(d,540,500,70,10+10*ease((e-0.3)/2.0),GREEN)
        txt(d,(540,650),'10 a 20 SEGUNDOS',fM,fill=YEL)
        if e>2.6:
            base=990
            for j,hh in enumerate([90,150,210,270]):
                if e>2.6+j*0.35:
                    x=300+j*160
                    d.rectangle((x-50,base-hh,x+50,base),fill=GREEN,outline='black',width=5)
                    txt(d,(x,base+35),f'S{j+1}',F(36,900),sw=5)
            txt(d,(540,1080),'+ TEMPO TODA SEMANA',F(48,900),sw=6)
        capy=1330
    a,b=L(8)
    if a<=t<b:
        dark=0.4;e=t-a
        txt(d,(540,390),'FAZ O TESTE HOJE',fM,fill=YEL)
        txt(d,(540,500),'QUANTOS SEGUNDOS?',fT)
        d.rounded_rectangle((170,620,910,730),40,fill=(255,255,255),outline='black',width=5)
        typed='47 segundos'[:max(0,int((e-0.6)/0.11))]
        d.text((215,675),typed if typed else 'Adicione um comentário…',font=F(44,700),fill=((20,20,20) if typed else (140,140,140)),anchor='lm')
    if capy:
        for (ca,cb,s) in caps:
            if ca<=t<cb: txt(d,(540,capy),s.upper().replace('…',''),fc,sw=9)
    # CTA (linha 9): faixa + presente desfocado; faltando 4 s canto; faltando 2 s centro forte
    a9=L(9)[0];rem=T-t
    if t>=a9 and rem>4.3:
        dark=max(dark,0.35);e=t-a9
        txt(d,(540,380),'COMENTA "TREINO"',F(84),fill=YEL,sw=9)
        txt(d,(540,470),'e ganhe um PRESENTE',fS)
        im.alpha_composite(card.copy(),(390,560))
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
            im.alpha_composite(card.resize((190,238)),(x0-215,760))
            im.alpha_composite(fr,(x0,660))
    return im,dark
def frame_at(bg,t):
    ov,dark=overlay(t)
    if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
    bg=bg.convert('RGBA');bg.alpha_composite(ov);return bg.convert('RGB')
if ONLY_FRAMES:
    for tt in [float(x) for x in sys.argv[1:]]:
        bgf=subprocess.check_output(['ffmpeg','-v','error','-ss',str(tt),'-i','bg.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        frame_at(Image.frombytes('RGB',(W,H),bgf[:W*H*3]),tt).save(f'chk/f_{tt:05.2f}.jpg',quality=85)
    sys.exit()
rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL51.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    b=rd.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),b),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
