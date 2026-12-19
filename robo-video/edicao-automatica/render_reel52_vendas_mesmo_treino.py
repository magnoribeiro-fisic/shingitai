"""Reel 52 (19/12/2026, sábado, VENDAS) — "Treina há meses e o corpo não muda? O problema é repetir o mesmo treino".
Trabalha em /home/claude/r52 (raw/, voz/, linhas.json). Uso: python3 este.py [t1 t2 ...] (só quadros de conferência)."""
import json, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
os.chdir('/home/claude/r52')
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
T=round(segs[-1][1]+0.6,2)
L=lambda i:segs[i]
# linha 7: três trechos de rep inteira (barra no L -> muscle up -> um braço só)
S7=segs[7][0]; C_L=(S7,S7+1.15); C_MU=(C_L[1],C_L[1]+2.6); C_1B=(C_MU[1],C_MU[1]+2.4)
APP0=C_1B[1]   # app entra quando termina a barra de um braço
def build():
    print('duracao',T)
    inputs=[];flt=[]
    for i,(a,b) in enumerate(segs):
        inputs+=['-i',f'voz/l{i:02d}.wav']; flt.append(f'[{i}]atempo={ATEMPO},adelay={int(a*1000)}|{int(a*1000)}[v{i}]')
    n=len(segs)
    inputs+=['-i','/home/claude/mus/Hit n Smash.mp3']
    flt.append(''.join(f'[v{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0[nar]')
    flt.append(f'[{n}]atrim=0:{T},volume=0.10,afade=t=in:d=0.3,afade=t=out:st={T-1.2}:d=1.2[mus]')
    flt.append('[nar][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[out]')
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',';'.join(flt),'-map','[out]','-t',str(T),'-ar','44100','audio.m4a'],check=True)
    # fundo: todos sem blusa + short preto, parque com céu aberto; 'antes' em P&B; sem carga; reps inteiras
    B=[('umbraco',8.0,segs[1][0]-0.07,''),               # gancho: muscle ups
       ('lcity_frente',1.5,segs[2][0]-segs[1][0]+0.07,''),# mesmo treino
       ('antigo',0.5,segs[3][0]-segs[2][0],'gray'),      # eu no começo (P&B)
       ('paralela',0.0,segs[4][0]-segs[3][0],''),        # sobrecarga progressiva
       ('mu_lcity',0.0,segs[6][0]-segs[4][0],'blur'),    # estudo (desfocado)
       ('paralela',segs[4][0]-segs[3][0],S7-segs[6][0],''),  # mais reps -> variação
       ('mu_lcity',0.5,C_L[1]-C_L[0],''),                # barra no L
       ('umbraco',17.8,C_MU[1]-C_MU[0],''),              # muscle up
       ('umbraco',0.0,C_1B[1]-C_1B[0],''),               # barra de um braço só
       ('umbraco',22.0,segs[9][0]-APP0,'blur'),          # app
       ('depois',0.0,segs[10][0]-segs[9][0],'photo'),    # depois = só a foto
       ('mu_lcity',1.6,None,'')]                         # CTA
    parts=[];acc=0;accF=0
    for k,(nm,a,d,mode) in enumerate(B):
        if d is None: d=T-acc
        nf=int(round((acc+d)*FPS))-accF   # cortes no grid de quadros (sem deriva)
        o=f'bg{k}.mp4'
        vf='scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'
        if mode=='gray': vf+=',hue=s=0,eq=contrast=1.1'
        if mode=='blur': vf+=',gblur=sigma=16'
        if mode=='photo':
            subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-framerate',str(FPS),'-t',str(d+0.5),'-i',f'raw/{nm}','-vf',vf+f",zoompan=z='1+0.0015*on':d=1:s=1080x1920:fps={FPS},setsar=1",'-frames:v',str(nf),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o],check=True)
        else:
            subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(d+0.3),'-i',f'raw/{nm}','-an','-vf',vf+f',fps={FPS},setsar=1','-frames:v',str(nf),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o],check=True)
        parts.append(o);acc+=d;accF+=nf
    open('bg.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','bg.txt','-t',str(T),'-c','copy','bg.mp4'],check=True)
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
app_forca=load_frames('raw/app_forca',420)
app_abd=load_frames('raw/app_abd',430)
_fc={}
def txt(d,xy,s,f,fill='white',sw=8,anchor='mm',maxw=790):
    while d.textlength(s,font=f)+2*sw>maxw and f.size>24:
        k=(f.size-4,getattr(f,'_w',900))
        if k not in _fc: _fc[k]=F(*k)
        f=_fc[k]
    d.text(xy,s,font=f,fill=fill,stroke_width=sw,stroke_fill='black',anchor=anchor)
GREEN=(70,235,110);YEL=(255,214,0);RED=(255,70,60);GREY=(150,150,150);BLUE=(90,170,255)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
caps=[]
for i,(s,(a,b)) in enumerate(zip(lines,segs)):
    if i>=8: continue   # app, depois e CTA sem legenda corrida
    ws=s.split();chunks=[];cur=[]
    for w in ws:
        if cur and (len(' '.join(cur+[w]))>15 or len(cur)>=3): chunks.append(cur);cur=[]
        cur.append(w)
    chunks.append(cur)
    tot=sum(len(' '.join(c))+2 for c in chunks);tt=a
    for c in chunks:
        d=(b-a)*(len(' '.join(c))+2)/tot;caps.append((tt,tt+d,' '.join(c)));tt+=d
fc=F(76);fT=F(110);fM=F(68);fS=F(52,800);fB=F(150);fX=F(40,700)
def bar(d,x,y,w,h,col):
    if w>2: d.rectangle((x,y,x+w,y+h),fill=col,outline='black',width=5)
def overlay(t):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);dark=0
    if t<4.6:   # gancho já no quadro 0
        dark=0.22
        txt(d,(540,370),'TREINA HÁ MESES',fM);txt(d,(540,480),'E O CORPO',fT,fill=YEL);txt(d,(540,590),'NÃO MUDA?',fT,fill=YEL)
        txt(d,(540,700),'O PROBLEMA É O MESMO TREINO',fS)
    a,b=L(1)
    if a<=t<b:
        dark=0.4
        txt(d,(540,330),'SEMPRE O MESMO TREINO',fS,fill=YEL)
        for j,(dia) in enumerate(['SEG','QUA','SEX']):
            if t>a+0.4+0.5*j: txt(d,(540,430+j*90),f'{dia} · 10 BARRAS',F(54,800),sw=6)
        if t>a+2.6: txt(d,(540,740),'CORPO PARADO',fT,fill=RED)
    a,b=L(2)
    if a<=t<b+0.14:
        txt(d,(540,400),'EU, NO COMEÇO',fM,fill=YEL);txt(d,(540,500),'0 BARRAS',fT)
    a,b=L(3)
    if a<=t<b+0.14:
        dark=0.5;txt(d,(540,320),'SOBRECARGA',fM,fill=YEL);txt(d,(540,400),'PROGRESSIVA',fM,fill=YEL)
        for j in range(4):   # degraus subindo
            e=ease((t-a-0.6-0.45*j)/0.5)
            x=200+j*175;hh=int((110+95*j)*e);y0=1000
            if e>0:
                d.rectangle((x,y0-hh,x+140,y0),fill=GREEN,outline='black',width=6)
                txt(d,(x+70,y0+45),f'SEM {j+1}',F(36,800),sw=5)
        if t>a+2.6: txt(d,(540,1120),'toda semana, um pouco mais',F(46,800),sw=6)
    a,b=L(4)
    if a<=t<b+0.14:
        dark=0.45;txt(d,(540,320),'ESTUDO 2022',fM,fill=YEL);txt(d,(540,395),'Plotkin e colaboradores · PeerJ',F(38,700),sw=5)
        if t>a+4.5:
            txt(d,(540,540),'GRUPO 1',F(44,800),sw=5,fill=BLUE);txt(d,(540,610),'↑ AUMENTAVA O PESO',F(56),sw=7)
        if t>a+6.0:
            txt(d,(540,740),'GRUPO 2',F(44,800),sw=5,fill=GREEN);txt(d,(540,810),'↑ SÓ AS REPETIÇÕES',F(56),sw=7)
    a,b=L(5)
    if a<=t<b+0.14:
        dark=0.45;txt(d,(540,320),'8 SEMANAS DEPOIS',fM,fill=YEL)
        e=ease((t-a-0.5)/0.9)
        for k,(nm,y) in enumerate([('MÚSCULO',470),('FORÇA',720)]):
            txt(d,(230,y),nm,F(46,800),sw=5,anchor='lm')
            txt(d,(230,y+62),'peso',F(32,700),sw=4,anchor='lm');bar(d,330,y+40,int(500*e),46,BLUE)
            txt(d,(230,y+122),'reps',F(32,700),sw=4,anchor='lm');bar(d,330,y+100,int(490*e),46,GREEN)
        if t>a+1.8: txt(d,(540,1000),'PRATICAMENTE O MESMO',F(58),fill=GREEN)
    a,b=L(6)
    if a<=t<S7:
        dark=0.4;txt(d,(540,320),'NO PARQUE, EU FAÇO ASSIM',fS,fill=YEL)
        if t>a+1.4:
            txt(d,(540,440),'1º · MAIS REPETIÇÕES',F(58),sw=7)
            seq=['6','8','10','12'];k=min(3,int((t-a-1.6)/0.55)) if t>a+1.6 else 0
            txt(d,(540,545),' → '.join(seq[:k+1])+' reps',F(54,800),sw=6,fill=GREEN)
        if t>a+3.4:
            txt(d,(540,680),'FICOU FÁCIL?',F(52,800),sw=6)
            txt(d,(540,770),'2º · VARIAÇÃO MAIS DIFÍCIL',F(58),sw=7,fill=YEL)
    if C_L[0]<=t<C_1B[1]:   # escada de variações sincronizada com o fundo
        if t<C_L[1]: s,n='BARRA NO L','1'
        elif t<C_MU[1]: s,n='MUSCLE UP','2'
        else: s,n='UM BRAÇO SÓ','3'
        txt(d,(540,330),f'PASSO {n}',fS,fill=YEL);txt(d,(540,430),s,fT)
    a,b=L(8)
    if a<=t<b+0.12:
        if t>=APP0:
            dark=0.3
            txt(d,(540,300),'METODOLOGIA SHIN GI TAI',F(58),fill=YEL);txt(d,(540,370),'aplicativo personalizado por nível',F(44,800),sw=6)
            fr=app_forca[min(int((t-APP0)*FPS),len(app_forca)-1)]
            fr=rounded(fr.crop((0,0,fr.width,min(fr.height,700))))
            im.alpha_composite(fr,((W-fr.width)//2,440))
            txt(d,(540,1250),'a progressão já vem pronta',F(46,800),sw=6,fill=GREEN)
    a,b=L(9)
    if a<=t<b+0.12:
        txt(d,(540,1380),'DO ZERO',fM);txt(d,(540,1480),'PRA ISSO',fT,fill=YEL)
    if t<L(8)[0]:
        for (ca,cb,s) in caps:
            if ca<=t<cb: txt(d,(540,1330),s.upper().replace('…',''),fc,sw=9)
    rem=T-t   # CTA: faltando 4 s canto semitransparente / faltando 2 s centro forte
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
    if len(sys.argv)>1 and sys.argv[1]=='build': build(); sys.exit()
    if len(sys.argv)>1:
        for ts in sys.argv[1:]:
            t=float(ts)
            bg=Image.open(subprocess.Popen(['ffmpeg','-v','error','-ss',str(t),'-i','bg.mp4','-frames:v','1','-f','image2pipe','-vcodec','png','-'],stdout=subprocess.PIPE).stdout)
            ov,dark=overlay(t);bg=bg.convert('RGB')
            if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
            bg=bg.convert('RGBA');bg.alpha_composite(ov);bg.convert('RGB').save(f'chk/q_{t:05.2f}.jpg',quality=85)
        sys.exit()
    rd=subprocess.Popen(['ffmpeg','-v','error','-i','bg.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.m4a','-c:v','libx264','-preset','veryfast','-crf','21','-maxrate','3.2M','-bufsize','6M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','reel52.mp4'],stdin=subprocess.PIPE)
    fi=0
    while True:
        b=rd.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        t=fi/FPS;bg=Image.frombytes('RGB',(W,H),b)
        ov,dark=overlay(t)
        if dark: bg=Image.blend(bg,Image.new('RGB',(W,H)),dark)
        bg=bg.convert('RGBA');bg.alpha_composite(ov);wr.stdin.write(bg.convert('RGB').tobytes());fi+=1
    wr.stdin.close();wr.wait();print('frames',fi)
