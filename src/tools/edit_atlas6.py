"""Equip labels 'Area' / 'Perk' - independent 4-letter words in the 64px window.
Atlas row3 tiles: 48=A 49=r 50=e 51=a  (Area) ; 52=P 53=e 54=r 55=k (Perk).
Records: label A [48,49,50,51,0]  label B [52,53,54,55,0]  (trailing 0 = blank,
as the original data already used). No tile shared. bg=0."""
import sys, struct
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from gfx import unpack_all, to_grid, from_grid, rebuild
SRC='/tmp/backup/IMG.DAT'; OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/work/IMG_EN.DAT'; MAX=439404
EXE_SRC='/tmp/backup/LANG1_CLASS.EXE'
EXE_OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/work/LANG1_EN.EXE'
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
PLAN={48:'A',49:'r',50:'e',51:'a', 52:'P',53:'e',54:'r',55:'k'}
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
print(f'verify IMG: {same} untouched identical, edits OK, problems={bad}')
# EXE records
e=bytearray(open(EXE_SRC,'rb').read())
assert [struct.unpack_from('<H',e,0xaac+2*k)[0] for k in range(5)]==[48,49,50,51,52]
assert [struct.unpack_from('<H',e,0xae4+2*k)[0] for k in range(5)]==[48,53,54,55,52]
for k,v in enumerate([48,49,50,51,0]):  struct.pack_into('<H',e,0xaac+2*k,v)
for k,v in enumerate([52,53,54,55,0]):  struct.pack_into('<H',e,0xae4+2*k,v)
open(EXE_OUT,'wb').write(bytes(e))
orig=open(EXE_SRC,'rb').read()
diffs=[hex(i) for i in range(len(orig)) if orig[i]!=e[i]]
print('label A now',[struct.unpack_from('<H',e,0xaac+2*k)[0] for k in range(5)])
print('label B now',[struct.unpack_from('<H',e,0xae4+2*k)[0] for k in range(5)])
print('EXE diffs vs LANG1_CLASS:',len(diffs),diffs)
