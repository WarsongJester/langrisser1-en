"""Build FONT from Langrisser IV SYSTEM.BIN (12x12/18B, same format as LangI)."""
import json, struct
SRC='/sessions/great-fervent-brahmagupta/mnt/uploads/SYSTEM.BIN'
d=open(SRC,'rb').read()
def tile(g):
    t=[[0]*12 for _ in range(12)]
    for y in range(12):
        for x in range(12):
            bi=y*12+x
            if d[g*18+(bi>>3)]>>(7-(bi&7))&1: t[y][x]=1
    return t
def pack(t):
    b=bytearray(18)
    for y in range(12):
        for x in range(12):
            if t[y][x]:
                bi=y*12+x; b[bi>>3]|=0x80>>(bi&7)
    return bytes(b)
# ---- L4 character -> glyph index ----
L4={' ':0x00,'"':0x01,'#':0x02,'$':0x03,'%':0x04,'&':0x05,"'":0x06,
    '(':0x11,')':0x12,'*':0x13,'+':0x14,':':0x15,';':0x16,'@':0x17,
    '[':0x32,'`':0x33,',':0x50,'.':0x51,'?':0x52,'-':0x53,'/':0x54}
for i,ch in enumerate('0123456789'): L4[ch]=0x07+i
for i,ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'): L4[ch]=0x18+i
for i,ch in enumerate('abcdefghijklmnopqrstuvwxyz'): L4[ch]=0x34+i
# ---- diacritic composition (raw L4 accents are broken; rebuild cleanly) ----
def bbox(t):
    xs=[x for y in range(12) for x in range(12) if t[y][x]]
    ys=[y for y in range(12) for x in range(12) if t[y][x]]
    return (min(xs),max(xs),min(ys),max(ys)) if xs else None
def compose(base_ch, kind):
    t=[r[:] for r in tile(L4[base_ch])]
    bb=bbox(t)
    if not bb: return t
    x0,x1,y0,y1=bb; cx=(x0+x1)//2
    if kind=='cedilla':
        for (dy,dx) in [(1,0),(2,0),(2,-1)]:
            yy,xx=y1+dy,cx+dx
            if 0<=yy<12 and 0<=xx<12: t[yy][xx]=1
        return t
    top=y0-1
    if top<0:                       # shift letter down to make room
        t=[[0]*12]+t[:11]; bb=bbox(t); x0,x1,y0,y1=bb; cx=(x0+x1)//2; top=y0-1
    marks={'diaeresis':[(top,x0),(top,x1)],
           'acute':[(top,cx+1),(top-1,cx+2)] if top>=1 else [(top,cx+1)],
           'grave':[(top,cx-1),(top-1,cx-2)] if top>=1 else [(top,cx-1)],
           'circumflex':[(top,cx),(top-1,cx-1),(top-1,cx+1)] if top>=1 else [(top,cx)],
           'tilde':[(top,x0),(top,x0+1),(top-1,x0+2),(top,x1)] if top>=1 else [(top,cx)],
           'ring':[(top-1,cx),(top,cx-1),(top,cx+1),(top-2,cx)] if top>=2 else [(top,cx)]}
    for (yy,xx) in marks[kind]:
        if 0<=yy<12 and 0<=xx<12: t[yy][xx]=1
    return t
ACCENTS={'ö':('o','diaeresis'),'ü':('u','diaeresis'),'ä':('a','diaeresis'),
         'ë':('e','diaeresis'),'ï':('i','diaeresis'),
         'é':('e','acute'),'á':('a','acute'),'í':('i','acute'),'ó':('o','acute'),'ú':('u','acute'),
         'è':('e','grave'),'à':('a','grave'),'ì':('i','grave'),'ò':('o','grave'),'ù':('u','grave'),
         'ê':('e','circumflex'),'â':('a','circumflex'),'î':('i','circumflex'),
         'ô':('o','circumflex'),'û':('u','circumflex'),
         'ñ':('n','tilde'),'å':('a','ring'),'ç':('c','cedilla'),
         'Ö':('O','diaeresis'),'Ü':('U','diaeresis'),'Ä':('A','diaeresis'),
         'É':('E','acute'),'Å':('A','ring'),'Ç':('C','cedilla'),'Ñ':('N','tilde')}
# ---- slots ----
SLOTS=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/en_charmap.json'))
used=set(SLOTS.values())
free=[g for g in range(0,236) if g not in used]
fi=iter(free)
for ch in ACCENTS:
    if ch not in SLOTS: SLOTS[ch]=next(fi)
json.dump(SLOTS,open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/en_charmap.json','w'),ensure_ascii=False)
# ---- build font (start from ORIGINAL JP font so untouched slots keep JP glyphs) ----
font=bytearray(open('/tmp/files/LANG1/FONT.DAT','rb').read())
placed=0
for ch,g in L4.items():
    slot=SLOTS.get(ch)
    if slot is not None: font[slot*18:(slot+1)*18]=pack(tile(g)); placed+=1
for ch,(b,k) in ACCENTS.items():
    slot=SLOTS.get(ch)
    if slot is not None: font[slot*18:(slot+1)*18]=pack(compose(b,k)); placed+=1
# '!' is inside the broken injected region -> draw it to match L4 metrics
if '!' in SLOTS:
    t=[[0]*12 for _ in range(12)]
    for y in range(1,7): t[y][1]=1
    t[8][1]=1
    font[SLOTS['!']*18:(SLOTS['!']+1)*18]=pack(t)
if '_' in SLOTS:
    t=[[0]*12 for _ in range(12)]
    for x in range(1,7): t[10][x]=1
    font[SLOTS['_']*18:(SLOTS['_']+1)*18]=pack(t)
if ' ' in SLOTS: font[SLOTS[' ']*18:(SLOTS[' ']+1)*18]=bytes(18)
open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/FONT_L4.DAT','wb').write(bytes(font))
print('FONT_L4.DAT built; glyphs placed:',placed,' charmap size:',len(SLOTS))
print('accent slots:',{c:SLOTS[c] for c in list(ACCENTS)[:6]})
