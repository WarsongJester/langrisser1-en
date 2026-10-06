"""Equip labels within the 64px texture window (tiles 48-55 only).
Label A [48,49,50,51,52]=R,a,n,g,e="Range". Label B [48,53,54,55,52]=R,a,i,s,e
="Raise" (shares tiles 48 & 52 with A; middle uses 53,54,55). Uses all 8
addressable tiles, no conflict, no EXE change. bg=0 transparent."""
import sys
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from gfx import unpack_all, to_grid, from_grid, rebuild
SRC='/tmp/backup/IMG.DAT'; OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/work/IMG_EN.DAT'; MAX=439404
L4=open('/sessions/great-fervent-brahmagupta/mnt/uploads/SYSTEM.BIN','rb').read()
def l4_tile(gi):
    t=[[0]*12 for _ in range(12)]
    for y in range(12):
        for x in range(12):
            bi=y*12+x
            if L4[gi*18+(bi>>3)]>>(7-(bi&7))&1: t[y][x]=1
    return t
IDX={}
for i,ch in enumerate('0123456789'): IDX[ch]=0x07+i
for i,ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'): IDX[ch]=0x18+i
for i,ch in enumerate('abcdefghijklmnopqrstuvwxyz'): IDX[ch]=0x34+i
TEXT,BG=1,0
def draw_tile(g,col,ch):
    cx=col*8; cy=24
    for y in range(8):
        for x in range(8): g[cy+y][cx+x]=BG
    if ch==' ': return
    t=l4_tile(IDX[ch])
    for y in range(8):
        for x in range(6):
            if t[y+1][x]: g[cy+y][cx+x]=TEXT
# tile -> letter (tile 48 = col0)
PLAN={48:'R',49:'a',50:'n',51:'g',52:'e', 53:'a',54:'i',55:'s'}
d,offs,blobs=unpack_all(SRC); edits={}
for idx in (0,342):
    g=to_grid(blobs[idx])
    for tile,ch in PLAN.items(): draw_tile(g,tile-48,ch)
    nb=from_grid(blobs[idx],g); assert len(nb)==len(blobs[idx]); edits[idx]=nb
o,n=rebuild(SRC,edits,OUT,max_size=MAX)
print(f'IMG {o}->{n} (slack {MAX-n})')
d2,o2,b2=unpack_all(OUT); bad=same=0
for i in blobs:
    if blobs[i] is None: continue
    if i in edits:
        if b2[i]!=edits[i]: bad+=1
    elif b2[i]!=blobs[i]: bad+=1; print('unexpected',i)
    else: same+=1
print(f'verify: {same} untouched identical, edits OK, problems={bad}')
print('label A [48,49,50,51,52] = R,a,n,g,e = Range')
print('label B [48,53,54,55,52] = R,a,i,s,e = Raise')
