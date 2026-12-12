import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
src='/home/claude/shingitai/app/bonecos/'
for n in ['barra-pronada-militar-a','barra-pronada-militar-b','australiana-pronada-militar-a','australiana-pronada-militar-b']:
    im=np.array(Image.open(src+n+'.webp').convert('RGB')).astype(int)
    mn=im.min(2); sat=im.max(2)-mn
    bgc=(mn>226)&(sat<16)
    lab,_=ndimage.label(bgc)
    border=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    sz=ndimage.sum(bgc,lab,range(1,lab.max()+1))
    big=[i+1 for i,v in enumerate(sz) if v>800]
    bg=np.isin(lab,list(border)+big)
    a=(~bg).astype(np.uint8)*255
    a=ndimage.binary_opening(a>0,iterations=1)
    # remove pequenas ilhas (sombra solta)
    lab2,nl=ndimage.label(a); sizes=ndimage.sum(a,lab2,range(1,nl+1))
    keep=np.isin(lab2,[i+1 for i,s in enumerate(sizes) if s>1500])
    A=Image.fromarray((keep*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    out=Image.fromarray(im.astype(np.uint8)).convert('RGBA');out.putalpha(A)
    out.save(f'bon/{n}.png'); print(n,out.size)
