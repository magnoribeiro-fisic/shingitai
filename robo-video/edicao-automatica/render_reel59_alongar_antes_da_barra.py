import json, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# Reel 59 (28/12/2026, segunda, VIRALIZAR VISUALIZAÇÃO): "Alongar parado antes da barra pode te deixar mais fraco"
# Molde: DgqTp72Ntkk (@treinadorakaroll, tese contraintuitiva + útil) + cenas 3D estilo animação do molde Dg5tv-7yWgL (@victorpareto).
# Base: render_reel56_pov_tipos_da_barra.py. Trabalha em /home/claude/r59 (linhas.json, voz/lNN.wav, raw/*.mov, raw/app.mp4, A.png, B.png)
os.chdir('/home/claude/r59')
W,H,FPS=1080,1920,30
FONT='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def F(sz,w=900):
    f=ImageFont.truetype(FONT,sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    f._w=w; return f
lines=json.load(open('linhas.json'))
ATEMPO=1.06; GAP=0.14
segs=[];t=0.05
for i,_ in enumerate(lines):
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'voz/l{i:02d}.wav']))/ATEMPO
    segs.append((t,t+d)); t+=d+GAP
T=round(segs[-1][1]+0.6,2); print('duracao',T)
L=lambda i:segs[i]
def b(i): return L(i)[0]
ONLY_FRAMES=len(sys.argv)>1
MUS='/home/claude/mus/freepd.com/Be Chillin.mp3'
if not os.path.exists('audio.m4a'):
    inputs=[];flt=[]
    for i,(a,b_) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-stream_loop','-1','-i',MUS]
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
# --- fundo: Magno real (sem blusa + short preto, parque com céu azul, sem carga, reps inteiras) + 2 cenas 3D estilo animação
LC='raw/lcity.mov'   # "Barras L-city" (5,5 s: barras no L-sit)
CO='raw/costas.mov'  # "Barra estilo Muscle up no L-city de costas (sem blusa)" (8,8 s)
cut=[0,b(1),b(3),b(5),b(7),b(8),b(9),T]
plan=[('v',LC,0.0,1.0),('img','A.png',0,0),('img','B.png',0,0),('v',CO,0.0,1.02),('v',LC,1.6,1.0),('img','A.png',0,0),('v',LC,0.0,1.0)]
if not os.path.exists('bg.mp4'):
    parts=[]
    for k,(kind,src,x,sp) in enumerate(plan):
        d=cut[k+1]-cut[k]; o=f'bg{k}.mp4'
        if kind=='v':
            vf=f'setpts={sp}*PTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},setsar=1'
            subprocess.run(['ffmpeg','-v','error','-y','-ss',str(x),'-i',src,'-t',f'{d:.3f}','-an','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16',o],check=True)
            real=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',o]))
            if real<d-0.05: print('AVISO clipe curto',k,real,d)
        else:
            nf=int(round(d*FPS))+2
            vf=(f'scale=2160:-2,crop=2160:3840,zoompan=z=\'1+0.10*on/{nf}\':x=\'iw/2-(iw/zoom/2)\':y=\'ih/2-(ih/zoom/2)\':d={nf}:s=1080x1920:fps={FPS},setsar=1')
            subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',src,'-t',f'{d:.3f}','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o],check=True)
        parts.append(o)
    open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-r',str(FPS),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','bg.mp4'],check=True)
# --- app (CTA, nunca em tela cheia): recorte "Força 80 circuitos e boneco 3D"
app=[]
aw=430
p=subprocess.Popen(['ffmpeg','-v','error','-i','raw/app.mp4','-vf',f'fps={FPS},scale={aw}:-2','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
ah=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0','raw/app.mp4']).decode().split(',')[1])
ah=int(round(ah*aw/720/2)*2)
while True:
    bb=p.stdout.read(aw*ah*3)
    if len(bb)<aw*ah*3: break
    app.append(Image.frombytes('RGB',(aw,ah),bb))
def appf(e): return app[min(int(e*FPS),len(app)-1)]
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
    pts=[(x-s*0.45,y),(x-s*0.12,y+s*0.35),(x+s*0.5,y-s*0.4)]
    d.line(pts,fill='black',width=int(s*0.34),joint='curve');d.line(pts,fill=c,width=int(s*0.2),joint='curve')
def cross(d,x,y,s,c=RED):
    for p_ in (((x-s/2,y-s/2),(x+s/2,y+s/2)),((x+s/2,y-s/2),(x-s/2,y+s/2))):
        d.line(p_,fill='black',width=int(s*0.34));d.line(p_,fill=c,width=int(s*0.2))
def arrow_down(d,x,y,s,c=RED):
    poly=[(x-s*0.18,y-s*0.5),(x+s*0.18,y-s*0.5),(x+s*0.18,y),(x+s*0.42,y),(x,y+s*0.5),(x-s*0.42,y),(x-s*0.18,y)]
    d.polygon(poly,fill=c,outline='black',width=5)
caps=[]
for i,(s,(a,b_)) in enumerate(zip(lines,segs)):
    if i in (0,len(lines)-1): continue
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
    # 0 — gancho já no quadro 0 (no céu, acima da cabeça)
    if t<b(1):
        dark=0.15
        txt(d,(540,270),'ALONGAR PARADO',F(74))
        txt(d,(540,360),'ANTES DA BARRA',F(74))
        txt(d,(540,470),'TE DEIXA MAIS FRACO',F(78),fill=YEL,sw=10)
    a,bb=L(1)
    if a<=t<bb:
        e=t-a
        txt(d,(540,290),'ALONGAMENTO PARADO',F(56),sw=7)
        secs=min(60,int(60*ease(e/4.0)))
        txt(d,(540,400),f'00:{secs:02d}' if secs<60 else '01:00',F(110),fill=RED if secs>=60 else 'white',sw=10)
        if e>4.6:
            arrow_down(d,250,1180,90); txt(d,(320,1180),'FORÇA NA HORA',F(56),fill=RED,sw=7,anchor='lm',maxw=600)
            capy=1420
    a,bb=L(2)
    if a<=t<bb:
        dark=0.6;blur=1;e=t-a
        txt(d,(540,340),'META-ANÁLISE · 2013',fM,fill=YEL);txt(d,(540,420),'Simic, Sarabon e Markovic',fs,sw=5)
        txt(d,(540,470),'Scand J Med Sci Sports',F(34,700),sw=5)
        n=int(104*ease((e-0.6)/1.8)) if e>0.6 else 0
        txt(d,(540,610),f'{n} ESTUDOS',F(96),sw=10)
        if e>3.6:
            base=1180;h1=360;h2=int(360*0.946)
            d.rectangle((270,base-h1,440,base),fill=(150,150,150),outline='black',width=6)
            s2=ease((e-3.9)/0.8); hh=int(h1-(h1-h2)*s2)
            d.rectangle((640,base-hh,810,base),fill=RED,outline='black',width=6)
            d.line((210,base,870,base),fill='black',width=8);d.line((210,base,870,base),fill='white',width=4)
            txt(d,(355,base+55),'ANTES',F(48),sw=7);txt(d,(725,base+55),'DEPOIS',F(48),fill=RED,sw=7)
            if e>4.8: txt(d,(725,base-hh-55),'−5,4%',F(64),fill=RED,sw=8,maxw=380)
            txt(d,(540,base+120),'força, em média, após alongar parado',F(36,700),sw=5)
        capy=1640
    a,bb=L(3)
    if a<=t<bb:
        e=t-a;dark=0.15
        txt(d,(540,245),'QUANTO MAIS TEMPO',F(60));txt(d,(540,325),'MAIOR A PERDA',F(76),fill=RED,sw=9)
    a,bb=L(4)
    if a<=t<bb:
        dark=0.6;blur=1;e=t-a
        txt(d,(540,340),'REVISÃO · 2016',fM,fill=YEL);txt(d,(540,420),'Behm e colaboradores',fs,sw=5)
        txt(d,(540,470),'Appl Physiol Nutr Metab',F(34,700),sw=5)
        top=640
        d.line((210,top,870,top),fill='black',width=8);d.line((210,top,870,top),fill='white',width=4)
        txt(d,(540,top-60),'PERDA DE FORÇA',F(44),sw=6)
        if e>2.2:
            h1=int(90*ease((e-2.2)/0.7))
            d.rectangle((270,top,440,top+max(h1,1)),fill=(255,160,150),outline='black',width=6)
            txt(d,(355,top+h1+50),'−1,1%',F(56),fill=(255,160,150),sw=7)
            txt(d,(355,top+h1+115),'MENOS DE',F(36),sw=5);txt(d,(355,top+h1+160),'1 MIN',F(48),sw=6)
        if e>5.6:
            h2=int(376*ease((e-5.6)/0.9))
            d.rectangle((640,top,810,top+max(h2,1)),fill=RED,outline='black',width=6)
            txt(d,(725,top+h2+50),'−4,6%',F(56),fill=RED,sw=7)
            txt(d,(725,top+h2+115),'1 MIN',F(48),sw=6);txt(d,(725,top+h2+160),'OU MAIS',F(36),sw=5)
        if e>7.4: txt(d,(540,1370),'por músculo',F(40,700),sw=5)
        capy=1640
    a,bb=L(5)
    if a<=t<bb:
        e=t-a
        txt(d,(540,280),'ANTES DA BARRA:',F(58),sw=7)
        if e>1.3: txt(d,(540,375),'AQUEÇO COM MOVIMENTO',F(66),fill=GREEN,sw=8)
    a,bb=L(6)
    if a<=t<bb:
        e=t-a;dd=bb-a
        items=[('GIRAR OS BRAÇOS',0.0),('ESCÁPULA PENDURADO',0.22),('SÉRIE LEVE',0.62)]
        for j,(s,fr) in enumerate(items):
            if e>fr*dd:
                y=280+j*95; check(d,200,y,54); txt(d,(250,y),s,F(56,900),sw=7,anchor='lm',maxw=640)
        if e>0.8*dd: txt(d,(540,560),'(bem longe da falha)',F(40,700),sw=5)
    a,bb=L(7)
    if a<=t<bb:
        e=t-a
        txt(d,(540,280),'1ª SÉRIE DE VERDADE',F(60),sw=7)
        if e>1.6: txt(d,(540,375),'JÁ SAI FORTE',F(84),fill=GREEN,sw=9)
    a,bb=L(8)
    if a<=t<bb and T-t>4.3:
        dark=0.55;blur=1;e=t-a
        txt(d,(540,330),'ALONGAMENTO',fM);txt(d,(540,420),'NÃO É VILÃO',F(84),fill=YEL,sw=9)
        if e>1.6:
            check(d,180,620,54);txt(d,(230,620),'CURTINHO → AQUECIMENTO',F(50,900),sw=7,anchor='lm',maxw=680)
        if e>2.9:
            check(d,180,720,54);txt(d,(230,720),'LONGO → FIM DO TREINO',F(50,900),sw=7,anchor='lm',maxw=680)
        capy=1420
    for (ca,cb,s) in caps:
        if ca<=t<cb and T-t>4.3: txt(d,(540,capy),s.upper().replace('…',''),fc,sw=9)
    # CTA: faltando 4 s canto semitransparente; faltando 2 s centro forte; app sempre sobreposto (nunca tela cheia)
    rem=T-t
    if rem<=4.3:
        if rem>2.0:
            dark=max(dark,0.2)
            ct=Image.new('RGBA',(W,H),(0,0,0,0));cd=ImageDraw.Draw(ct)
            txt(cd,(160,1060),'Comenta',F(50,800),sw=6,anchor='lm');txt(cd,(160,1125),'"TREINO"',F(66),fill=YEL,sw=7,anchor='lm')
            txt(cd,(160,1185),'que te envio o link do meu',F(32,700),sw=5,anchor='lm')
            txt(cd,(160,1225),'aplicativo personalizado',F(32,700),sw=5,anchor='lm')
            ct.putalpha(Image.eval(ct.getchannel('A'),lambda v:int(v*0.6)));im.alpha_composite(ct)
            fr=appf(4.3-rem).resize((300,int(ah*300/aw))).convert('RGBA');fr.putalpha(115)
            im.alpha_composite(fr,(1080-150-300,760))
        else:
            dark=max(dark,0.55)
            txt(d,(540,300),'Comenta',F(66,800));txt(d,(540,405),'"TREINO"',F(116),fill=YEL,sw=10)
            txt(d,(540,500),'que te envio o link do meu',F(40,800),sw=5)
            txt(d,(540,555),'aplicativo personalizado',F(40,800),sw=5,fill=GREEN)
            fr=appf(4.3-rem).convert('RGBA')
            m=Image.new('L',fr.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,fr.size[0]-1,fr.size[1]-1),28,fill=255);fr.putalpha(m)
            sc=min(1,640/fr.size[1]);fr=fr.resize((int(fr.size[0]*sc),int(fr.size[1]*sc)))
            im.alpha_composite(fr,((W-fr.size[0])//2,620))
            txt(d,(540,620+fr.size[1]+55),'80 CIRCUITOS + boneco 3D',F(50),fill=YEL,sw=7)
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
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','4M','-bufsize','8M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','REEL59.mp4'],stdin=subprocess.PIPE)
fi=0
while True:
    bb=rd.stdout.read(W*H*3)
    if len(bb)<W*H*3: break
    wr.stdin.write(frame_at(Image.frombytes('RGB',(W,H),bb),fi/FPS).tobytes());fi+=1
wr.stdin.close();wr.wait();print('frames',fi)
