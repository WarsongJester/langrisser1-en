"""PoC: translate the equip-screen label glyphs in IMG.DAT entry 342."""
import sys, struct
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from gfx import unpack_all, to_grid, from_grid, rebuild
from lzcodec import decompress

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

TEXT, BG = 1, 7          # palette indices measured from the atlas

def draw_cell(g, cx, cy, ch):
    """Blank an 8x8 cell and draw one L4 letter into it."""
    for y in range(8):
        for x in range(8):
            g[cy+y][cx+x]=BG
    if ch==' ': return
    t=l4_tile(L4IDX[ch])
    # L4 caps occupy rows 1..8, cols 0..4 -> place at rows 0..7 of the cell
    for y in range(8):
        for x in range(6):
            if t[y+1][x]: g[cy+y][cx+x]=TEXT

def main():
    d,offs,blobs=unpack_all('/tmp/files/LANG1/IMG.DAT')
    b=blobs[342]
    g=to_grid(b)
    # row y=24 holds: し き は ん い ゅ う せ  (cells at x = 0,8,16,24,32,40,48,56)
    # label "Command Range" = cells 0,8,16,24,32 ; "Modifier" = cells 0,40,48,56,32
    plan={0:'R',8:'a',16:'n',24:'g',32:'e',40:'M',48:'o',56:'d'}
    for cx,ch in plan.items():
        draw_cell(g,cx,24,ch)
    newb=from_grid(b,g)
    assert len(newb)==len(b), (len(newb),len(b))
    o,n=rebuild('/tmp/files/LANG1/IMG.DAT', {342:newb},
                '/sessions/great-fervent-brahmagupta/mnt/outputs/work/IMG_EN.DAT',
                max_size=439404)
    print(f'IMG.DAT rebuilt {o} -> {n} bytes  (slack {439404-n})')
    # verify: every entry still decodes; 342 == our edit; others byte-identical
    d2,offs2,blobs2=unpack_all('/sessions/great-fervent-brahmagupta/mnt/outputs/work/IMG_EN.DAT')
    bad=0; same=0
    for i in blobs:
        if blobs[i] is None: continue
        if i==342:
            if blobs2[i]!=newb: bad+=1; print('  342 MISMATCH')
        elif blobs2[i]!=blobs[i]: bad+=1; print('  entry',i,'changed unexpectedly')
        else: same+=1
    print(f'verify: {same} entries byte-identical, edited entry OK, problems={bad}')
main()
