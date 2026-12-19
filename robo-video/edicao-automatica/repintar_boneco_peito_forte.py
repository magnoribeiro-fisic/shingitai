import numpy as np
from PIL import Image, ImageFilter
import colorsys,sys
def proc(fi,fo):
    im=Image.open(fi).convert('RGBA');a=np.asarray(im).astype(np.float32)/255
    rgb=a[...,:3];al=a[...,3]
    mx=rgb.max(-1);mn=rgb.min(-1);S=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)
    r,g,b=rgb[...,0],rgb[...,1],rgb[...,2]
    red=(r>g+0.06)&(r>b+0.04)&(al>0.5)
    strong=red&(S>0.5)
    light=red&(S<=0.5)&(S>0.1)
    op=Image.fromarray((light*255).astype(np.uint8)).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(9))
    lo=np.asarray(op)>0
    strong=strong|(light&~lo); light=light&lo
    def soft(m,rad=2): return np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))).astype(np.float32)/255
    ms,ml=soft(strong),soft(light)
    # sombreamento: luminância relativa dentro de cada região
    lum=0.3*r+0.59*g+0.11*b
    def norm(m):
        v=lum[m>0.5]; lo,hi=np.percentile(v,3),np.percentile(v,97); return np.clip((lum-lo)/(hi-lo+1e-6),0,1)
    shs,shl=norm(strong),norm(light)
    # forte novo (onde era claro): #D60000 com volume
    k=shl**1.4
    new_strong=np.stack([0.42+0.55*k,0.02+0.22*k**2,0.03+0.2*k**2],-1)
    # claro novo (onde era forte): rosado #FF7A7A ~ claro
    new_light=np.stack([0.93+0.06*shs,0.64+0.25*shs,0.62+0.25*shs],-1)
    out=rgb*(1-ms[...,None]-ml[...,None]).clip(0,1)+new_light*ms[...,None]+new_strong*ml[...,None]
    o=np.dstack([out.clip(0,1),al]);Image.fromarray((o*255).astype(np.uint8)).save(fo)
proc(sys.argv[1],sys.argv[2])
