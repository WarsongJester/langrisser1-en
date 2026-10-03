"""Rebuild FONT_FFT.DAT from the FFT PSD using the CURRENT en_charmap slots."""
from PIL import Image
import numpy as np, json
im=Image.open('/sessions/great-fervent-brahmagupta/mnt/uploads/font-white.psd').convert('L')
a=np.asarray(im); CW,CH=10,14; oy=2
def cellbits(r,c):
    y0=oy+r*CH; x0=c*CW; return (a[y0:y0+12,x0:x0+CW]>40)
SLOTS=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/en_charmap.json'))
cmap={}
for i in range(10): cmap[str(i)]=(0,i)
for i,ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"): cmap[ch]=(0,10+i)
for i,ch in enumerate("abcdefghijklmnopqrs"): cmap[ch]=(0,36+i)
for i,ch in enumerate("tuvwxyz"): cmap[ch]=(1,i)
cmap['!']=(1,7); cmap['?']=(1,9); cmap[':']=(1,15); cmap['.']=(1,40); cmap[',']=(4,13); cmap['-']=(4,11)
VOFF=1
def tile(ch):
    g=cellbits(*cmap[ch]); t=[[0]*12 for _ in range(12)]
    for y in range(12):
        sy=y-VOFF
        if 0<=sy<12:
            for x in range(10):
                if g[sy,x]: t[y][x]=1
    return t
def pack(t):
    b=bytearray(18)
    for y in range(12):
        for x in range(12):
            if t[y][x]:
                bi=y*12+x; b[bi>>3]|=0x80>>(bi&7)
    return bytes(b)
def underscore():
    t=[[0]*12 for _ in range(12)]
    for x in range(1,8): t[10][x]=1
    return t
base=bytearray(open('/tmp/files/LANG1/FONT.DAT','rb').read())   # start from ORIGINAL font
for ch,cell in cmap.items():
    g=SLOTS.get(ch)
    if g is not None: base[g*18:(g+1)*18]=pack(tile(ch))
# underscore + space
if '_' in SLOTS: base[SLOTS['_']*18:(SLOTS['_']+1)*18]=pack(underscore())
if ' ' in SLOTS: base[SLOTS[' ']*18:(SLOTS[' ']+1)*18]=bytes(18)
open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/FONT_FFT.DAT','wb').write(bytes(base))
print('FONT_FFT.DAT rebuilt at new slots; chars placed:',len(cmap)+2)
