"""Equip-screen labels done properly via tilemap repoint.
Atlas entry0/342 row y=24 = tile row 3 (16 tiles wide).
Label A (Range) uses tiles 48-52 (cells x=0,8,16,24,32).
Label B was tiles [48,53,54,55,52] ('RMode', shares tiles with A) -> repoint in
EXE to FREE tiles 57-61 (cells x=72,80,88,96,104) and draw 'Bonus' there.
Only tiles 48-52 and 57-61 are edited; everything else stays pristine."""
import sys, struct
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

TEXT, BG = 1, 0   # ink=1, transparent background=0 (matches original glyphs)
def draw_tile(g, col, ch):
    cx=col*8; cy=24
    for y in range(8):
        for x in range(8): g[cy+y][cx+x]=BG
    if ch==' ': return
    t=l4_tile(L4IDX[ch])
    for y in range(8):
        for x in range(6):
            if t[y+1][x]: g[cy+y][cx+x]=TEXT

# tile 48 = row3 col0. col = tile-48.
PLAN={48:'R',49:'a',50:'n',51:'g',52:'e',   # label A
      57:'B',58:'o',59:'n',60:'u',61:'s'}    # label B (free tiles)

d,offs,blobs=unpack_all(SRC)
edits={}
for idx in (0,342):
    g=to_grid(blobs[idx])
    for tile,ch in PLAN.items(): draw_tile(g, tile-48, ch)
    nb=from_grid(blobs[idx],g); assert len(nb)==len(blobs[idx])
    edits[idx]=nb
o,n=rebuild(SRC, edits, OUT, max_size=MAX)
print(f'IMG.DAT {o} -> {n} bytes (slack {MAX-n})')
d2,offs2,blobs2=unpack_all(OUT)
bad=same=0
for i in blobs:
    if blobs[i] is None: continue
    if i in edits:
        if blobs2[i]!=edits[i]: bad+=1
    elif blobs2[i]!=blobs[i]: bad+=1; print('unexpected change',i)
    else: same+=1
print(f'verify IMG: {same} untouched identical, edits OK, problems={bad}')

# ---- EXE: repoint label B tile list [48,53,54,55,52] -> [57,58,59,60,61] ----
EXE_SRC='/tmp/backup/LANG1.EXE'
EXE_OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/work/LANG1_EN.EXE'
e=bytearray(open(EXE_SRC,'rb').read())
off=0xae4
old=[struct.unpack_from('<H',e,off+2*k)[0] for k in range(5)]
assert old==[48,53,54,55,52], old
for k,v in enumerate([57,58,59,60,61]): struct.pack_into('<H',e,off+2*k,v)
# keep the existing x-advance patch too (0x6b2c: 0x24420003 -> 0x24420002)
adv=struct.unpack_from('<I',e,0x6b2c)[0]
if adv==0x24420003: struct.pack_into('<I',e,0x6b2c,0x24420002); print('applied advance patch')
elif adv==0x24420002: print('advance patch already present in source')
else: print('WARN advance word=',hex(adv))
open(EXE_OUT,'wb').write(bytes(e))
new=[struct.unpack_from('<H',e,off+2*k)[0] for k in range(5)]
print('label B tiles now', new, '-> EXE written', len(e),'bytes')
# sanity: only intended diffs vs source
orig=open(EXE_SRC,'rb').read()
diffs=[i for i in range(len(orig)) if orig[i]!=e[i]]
print('EXE byte diffs vs original:', len(diffs), 'at', [hex(x) for x in diffs])
