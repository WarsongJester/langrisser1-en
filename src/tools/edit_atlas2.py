"""Translate equip-screen label glyphs in BOTH UI atlases (entry 0 and 342).
342 was edited before with no on-screen change -> live equip screen likely
reads entry 0. Edit both so whichever is used shows Latin."""
import sys
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from gfx import unpack_all, to_grid, from_grid, rebuild

SRC='/tmp/backup/IMG.DAT'
OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/work/IMG_EN.DAT'
MAX=439404

L4=open('/sessions/great-fervent-brahmagupta/mnt/uploads/SYSTEM.BIN','rb').read()
def l4_tile(gi):
    t=[[0]*12 for _ in range(12)]
    for y in range(12):
        for x in range(12):
            bi=y*12+x
            if L4[gi*18+(bi>>3)]>>(7-(bi&7))&1: t[y][x]=1
    return t
L4IDX={}
for i,ch in enumerate('0123456789'): L4IDX[ch]=0x07+i
for i,ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'): L4IDX[ch]=0x18+i
for i,ch in enumerate('abcdefghijklmnopqrstuvwxyz'): L4IDX[ch]=0x34+i

TEXT, BG = 1, 0
def draw_cell(g, cx, cy, ch):
    for y in range(8):
        for x in range(8): g[cy+y][cx+x]=BG
    if ch==' ': return
    t=l4_tile(L4IDX[ch])
    for y in range(8):
        for x in range(6):
            if t[y+1][x]: g[cy+y][cx+x]=TEXT

PLAN={0:'R',8:'a',16:'n',24:'g',32:'e',40:'M',48:'o',56:'d'}

d,offs,blobs=unpack_all(SRC)
edits={}
for idx in (0,342):
    g=to_grid(blobs[idx])
    for cx,ch in PLAN.items(): draw_cell(g,cx,24,ch)
    nb=from_grid(blobs[idx],g)
    assert len(nb)==len(blobs[idx])
    edits[idx]=nb

o,n=rebuild(SRC, edits, OUT, max_size=MAX)
print(f'IMG.DAT {o} -> {n} bytes (slack {MAX-n})')
d2,offs2,blobs2=unpack_all(OUT)
bad=same=0
for i in blobs:
    if blobs[i] is None: continue
    if i in edits:
        if blobs2[i]!=edits[i]: bad+=1; print('  edit',i,'MISMATCH')
    elif blobs2[i]!=blobs[i]: bad+=1; print('  entry',i,'changed unexpectedly')
    else: same+=1
print(f'verify: {same} untouched identical, {len(edits)} edits OK, problems={bad}')
