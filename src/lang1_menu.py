#!/usr/bin/env python3
"""
Langrisser I (PSX) in-battle COMMAND-MENU translator
====================================================
Turns the in-battle menus (the kanji buttons that pop up when you select a
unit) into English:

    Command ring:            ORDER sub-menu (troop orders):
        移動  ->  MOVE           戦闘  ->  FIGHT
        攻撃  ->  ATTACK         突撃  ->  ATTACK
        魔法  ->  MAGIC          防御  ->  DEFEND
        召喚  ->  SUMMON         手動  ->  MOVE
        治療  ->  HEAL
        指令  ->  ORDER

(The game reuses the same 撃/動 tiles for 攻撃/突撃 and 移動/手動, so those two
sub-menu items match the command ring by necessity.)

It also translates the scenario-prep screen (-> TROOPS / EQUIP / PLACE / SORTIE),
the equip/shop submenu (-> EQUIP / BUY / SELL), and the in-battle system menu
(セーブ/ロード/勝利条件/ゲーム設定/フェイズ終了 -> SAVE / LOAD / VICTORY / CONFIG /
END), and the config submenu (-> SPEED / SCREEN / COMBAT, FAST / NORMAL).  Every
menu uses one compact word style: the English word is painted onto blank font
tiles (or, for menu-specific kanji, onto the kanji tile in place) and the menu's
records are repointed, so NO shared kanji break.  Edit PREP / SYSTEM / CONFIG /
COMPOUNDS / WORDS to change wording.

It edits LANG1/IMG.DAT (font) and LANG1.EXE (the prep label records) on the
disc; nothing else is touched.  Self-contained: no other files needed.

USAGE
-----
        python lang1_menu.py apply "Langrisser I & II (English WIP) (Track 1).bin"

  * Make a backup of your .bin first.
  * It checks that the rebuilt graphics still fit BEFORE writing anything.
    If they don't fit, it reports the problem and makes NO changes.
  * Cold-boot the game (no save-state) to see the change.

If you ever want DIFFERENT words, edit the WORDS dict below (keep each word to
6 letters or fewer, A-Z only) and run apply again.
"""
import sys, struct

# ======================================================================
#  LZ codec  (exact port of LANG1.EXE 0x80011ba4 decoder + matching writer)
# ======================================================================
class _R:
    def __init__(s,d,p=0): s.d=d; s.p=p; s.cnt=8; s.buf=0
    def bit(s):
        if s.cnt==8: s.buf=s.d[s.p]; s.p+=1; s.cnt=0
        s.cnt+=1; r=1 if (s.buf&0x80) else 0; s.buf=(s.buf<<1)&0xFF; return r
    def bits8(s):
        c=s.cnt
        if c==8: v=s.d[s.p]; s.p+=1; s.buf=0; return v
        n=s.d[s.p]; s.p+=1; v=(s.buf+(n>>(8-c)))&0xFF; s.buf=(n<<c)&0xFF; return v
    def bits4(s):
        c=s.cnt
        if c<5: v=(s.buf>>4)&0xF; s.cnt=c+4; s.buf=(s.buf<<4)&0xFF; return v
        n=s.d[s.p]; s.p+=1; v=((s.buf>>4)+(n>>(12-c)))&0xF; s.cnt=c-4; s.buf=(n<<(c-4))&0xFF; return v

def decompress(data,pos=0):
    r=_R(data,pos); out=bytearray()
    def copy(dist,ln):
        st=len(out)-dist
        for i in range(ln): out.append(out[st+i] if 0<=st+i<len(out) else 0)
    while True:
        if r.bit():
            if r.bit(): out.append(r.bits8())
            elif not r.bit(): out.append(r.bits4())
            else: out.append({(0,0):0x10,(0,1):0x30,(1,0):0x80,(1,1):0xFF}[(r.bit(),r.bit())])
        else:
            d4=lambda v: v if v else 16
            d8=lambda v: v if v else 256
            if not r.bit(): copy(d4(r.bits4()),1)
            elif not r.bit(): copy(d4(r.bits4()),2)
            elif not r.bit(): copy(d4(r.bits4()),3)
            elif not r.bit(): copy(d8(r.bits8()),2)
            elif not r.bit(): copy(d8(r.bits8()),3)
            elif not r.bit(): copy(d8(r.bits8()),4)
            elif not r.bit(): L=r.bits4()+5; copy(d8(r.bits8()),L)
            else: break
    return bytes(out)

class _W:
    def __init__(s): s.out=bytearray(); s.cnt=8; s.idx=-1
    def bit(s,b):
        if s.cnt==8: s.out.append(0); s.idx=len(s.out)-1; s.cnt=0
        if b: s.out[s.idx]|=0x80>>s.cnt
        s.cnt+=1
    def bits8(s,v):
        v&=0xFF; c=s.cnt
        if c==8: s.out.append(v); return
        hi=8-c; s.out[s.idx]|=(v>>c)&((1<<hi)-1); s.out.append(((v<<hi)&0xFF)); s.idx=len(s.out)-1
    def bits4(s,v):
        v&=0xF; c=s.cnt
        if c<5:
            s.out[s.idx]|=v<<(4-c); s.cnt=c+4; return
        avail=8-c; s.out[s.idx]|=(v>>(4-avail))&((1<<avail)-1); rem=4-avail
        s.out.append(((v&((1<<rem)-1))<<(8-rem))&0xFF); s.idx=len(s.out)-1; s.cnt=c-4
    def data(s): return bytes(s.out)

_SPEC={0x10:(0,0),0x30:(0,1),0x80:(1,0),0xFF:(1,1)}
def _lit_cost(b): return 5 if b in _SPEC else (7 if b<16 else 10)
def _emit_lit(w,b):
    if b in _SPEC: a,c=_SPEC[b]; w.bit(1);w.bit(0);w.bit(1);w.bit(a);w.bit(c)
    elif b<16: w.bit(1);w.bit(0);w.bit(0); w.bits4(b)
    else: w.bit(1);w.bit(1); w.bits8(b)
def _emit_match(w,dist,ln):
    d4=dist if dist<16 else (0 if dist==16 else None)
    if ln==1 and d4 is not None: w.bit(0);w.bit(0); w.bits4(d4); return
    if ln==2 and d4 is not None: w.bit(0);w.bit(1);w.bit(0); w.bits4(d4); return
    if ln==3 and d4 is not None: w.bit(0);w.bit(1);w.bit(1);w.bit(0); w.bits4(d4); return
    d8=dist&0xFF
    if ln==2: w.bit(0);w.bit(1);w.bit(1);w.bit(1);w.bit(0); w.bits8(d8); return
    if ln==3: w.bit(0);w.bit(1);w.bit(1);w.bit(1);w.bit(1);w.bit(0); w.bits8(d8); return
    if ln==4: w.bit(0);w.bit(1);w.bit(1);w.bit(1);w.bit(1);w.bit(1);w.bit(0); w.bits8(d8); return
    for b in (0,1,1,1,1,1,1,0): w.bit(b)
    w.bits4(ln-5); w.bits8(d8)
def _match_cost(dist,ln):
    small=dist<=16
    if ln==1: return 6 if small else None
    if ln==2: return 7 if small else 13
    if ln==3: return 8 if small else 14
    if ln==4: return 15
    if 5<=ln<=20: return 20
    return None
def compress(data):
    n=len(data); INF=float('inf')
    cost=[INF]*(n+1); cost[n]=8; choice=[None]*(n+1)
    for i in range(n-1,-1,-1):
        b=data[i]; best=_lit_cost(b)+cost[i+1]; ch=('L',b)
        maxd=min(256,i)
        for d in range(1,maxd+1):
            L=0
            while L<20 and i+L<n and data[i+L]==data[i+L-d]: L+=1
            if L==0: continue
            cands=[1,2,3,4]+([L] if L>=5 else [])
            for l in cands:
                if l>L: continue
                c=_match_cost(d,l)
                if c is None: continue
                tot=c+cost[i+l]
                if tot<best: best=tot; ch=('M',d,l)
        cost[i]=best; choice[i]=ch
    w=_W(); i=0
    while i<n:
        ch=choice[i]
        if ch[0]=='L': _emit_lit(w,ch[1]); i+=1
        else: _emit_match(w,ch[1],ch[2]); i+=ch[2]
    for b in (0,1,1,1,1,1,1,1): w.bit(b)
    return w.data()

# ======================================================================
#  CD-ROM Mode2/Form1 EDC/ECC
# ======================================================================
_edc_lut=[]
for _i in range(256):
    _e=_i
    for _ in range(8): _e=(_e>>1)^(0xD8018001 if _e&1 else 0)
    _edc_lut.append(_e)
def _edc(data):
    e=0
    for b in data: e=(e>>8)^_edc_lut[(e^b)&0xFF]
    return e
_ff=[0]*256; _fb=[0]*256
for _i in range(256):
    _j=((_i<<1)^(0x11D if _i&0x80 else 0))&0xFF; _ff[_i]=_j; _fb[_i^_j]=_i
def _wpq(address,data,mc,nc,mm,ni,out,oo):
    size=mc*nc
    for major in range(mc):
        index=(major>>1)*mm+(major&1); a=0; b=0
        for minor in range(nc):
            temp=address[index] if index<4 else data[index-4]
            index+=ni
            if index>=size: index-=size
            a^=temp; b^=temp; a=_ff[a]
        a=_fb[_ff[a]^b]; out[oo+major]=a; out[oo+major+mc]=a^b
def fix_form1(sec):
    edc=_edc(sec[16:2072]); sec[2072:2076]=struct.pack('<I',edc)
    address=bytes(4); data=sec[16:16+2060]; ecc=bytearray(276)
    _wpq(address,data,86,24,2,86,ecc,0)
    _wpq(address,bytes(sec[16:16+2060])+bytes(ecc[:172]),52,43,86,88,ecc,172)
    sec[2076:2352]=ecc

# ======================================================================
#  IMG.DAT container helpers
# ======================================================================
def _offs(img):
    n=struct.unpack_from('<I',img,0)[0]//4
    return [struct.unpack_from('<I',img,i*4)[0] for i in range(n)]
def _img_dims(blob): wt,ht=struct.unpack_from('<2H',blob,4); return wt*8,ht*8
def _to_grid(blob):
    W,H=_img_dims(blob); px=blob[8:8+W*H//2]; g=[[0]*W for _ in range(H)]; o=0
    for y in range(H):
        for x in range(0,W,2):
            b=px[o]; o+=1; g[y][x]=b&0xF; g[y][x+1]=b>>4
    return g
def _from_grid(blob,g):
    W=len(g[0]); H=len(g); out=bytearray(blob[:8])
    for y in range(H):
        for x in range(0,W,2): out.append((g[y][x]&0xF)|((g[y][x+1]&0xF)<<4))
    return bytes(out)
def _rebuild(img, edits):
    """edits: {index:new_blob}. Recompress edited entries, keep original bytes
    for the rest, and PRESERVE offset aliasing (several table slots may point at
    one shared stream) so we never double-store a stream."""
    offs=_offs(img); n=len(offs)
    distinct=sorted(set(offs))
    nxt={o:(distinct[i+1] if i+1<len(distinct) else len(img)) for i,o in enumerate(distinct)}
    # one payload per distinct source offset; if any slot at that offset is
    # edited, the whole alias group takes the edited stream.
    payload={}
    for o in distinct:
        ed=[i for i in range(n) if offs[i]==o and i in edits]
        payload[o]=compress(edits[ed[0]]) if ed else img[o:nxt[o]]
    pos={}; cur=n*4
    for o in distinct: pos[o]=cur; cur+=len(payload[o])
    new_offs=[pos[offs[i]] for i in range(n)]
    buf=bytearray()
    for o in new_offs: buf+=struct.pack('<I',o)
    for o in distinct: buf+=payload[o]
    return bytes(buf)

# ======================================================================
#  ISO-9660 file locate  (root, then LANG1 sub-directory)
# ======================================================================
SEC=2352; DOFF=24
def _rs(f,lba): f.seek(lba*SEC+DOFF); return f.read(2048)
def _find(f,name):
    pvd=_rs(f,16)
    rlba=struct.unpack_from('<I',pvd,156+2)[0]; rlen=struct.unpack_from('<I',pvd,156+10)[0]
    def pdir(lba,length):
        data=b''
        for i in range((length+2047)//2048): data+=_rs(f,lba+i)
        ents=[]; p=0
        while p<length:
            L=data[p]
            if L==0: p=(p//2048+1)*2048; continue
            elba=struct.unpack_from('<I',data,p+2)[0]; size=struct.unpack_from('<I',data,p+10)[0]
            fl=data[p+25]; nlen=data[p+32]; nm=data[p+33:p+33+nlen].split(b';')[0].decode('latin1')
            ents.append((nm,elba,size,fl)); p+=L
        return ents
    root=pdir(rlba,rlen)
    for nm,lba,size,fl in root:
        if nm==name: return lba,size
    for nm,lba,size,fl in root:
        if fl&2 and nm not in ('','\x00','\x01'):
            for nm2,lba2,size2,fl2 in pdir(lba,size):
                if nm2==name: return lba2,size2
    raise SystemExit("Could not find %s on the disc"%name)

# ======================================================================
#  Command-ring layout (screen-cell -> font tile) + English pixel font
#  Derived from a live command-ring RAM capture.
# ======================================================================
LAYOUT={
 "Move":  [[0,0,38,96,96],[1,0,38,104,96],[2,0,38,0,104],[3,0,38,8,104],
           [0,1,38,112,96],[1,1,38,120,96],[2,1,38,16,104],[3,1,38,24,104]],
 "Attack":[[0,0,38,32,104],[1,0,38,40,104],[2,0,37,0,56],[3,0,37,8,56],
           [0,1,38,48,104],[1,1,38,56,104],[2,1,37,16,56],[3,1,37,24,56]],
 "Magic": [[0,0,38,64,104],[1,0,38,72,104],[2,0,38,96,104],[3,0,38,104,104],
           [0,1,38,80,104],[1,1,38,88,104],[2,1,38,112,104],[3,1,38,120,104]],
 "Heal":  [[0,0,38,64,112],[1,0,38,72,112],[2,0,38,96,112],[3,0,38,104,112],
           [0,1,38,80,112],[1,1,38,88,112],[2,1,38,112,112],[3,1,38,120,112]],
 "Order": [[0,0,37,64,16],[1,0,37,72,16],[2,0,38,0,120],[3,0,38,8,120],
           [0,1,37,80,16],[1,1,37,88,16],[2,1,38,16,120],[3,1,38,24,120]],
 "Summon":[[0,0,38,0,112],[1,0,38,8,112],[2,0,38,32,112],[3,0,38,40,112],
           [0,1,38,16,112],[1,1,38,24,112],[2,1,38,48,112],[3,1,38,56,112]],
 # --- ORDER sub-menu (troop orders); items 2 & 4 share tiles with ATTACK/MOVE ---
 "o_fight": [[0,0,37,0,120],[1,0,37,8,120],[2,0,37,32,120],[3,0,37,40,120],
             [0,1,37,16,120],[1,1,37,24,120],[2,1,37,48,120],[3,1,37,56,120]],
 "o_attack":[[0,0,39,0,72],[1,0,39,8,72],[2,0,37,0,56],[3,0,37,8,56],
             [0,1,39,16,72],[1,1,39,24,72],[2,1,37,16,56],[3,1,37,24,56]],
 "o_defend":[[0,0,39,0,8],[1,0,39,8,8],[2,0,39,32,8],[3,0,39,40,8],
             [0,1,39,16,8],[1,1,39,24,8],[2,1,39,48,8],[3,1,39,56,8]],
 "o_move":  [[0,0,39,64,8],[1,0,39,72,8],[2,0,38,0,104],[3,0,38,8,104],
             [0,1,39,80,8],[1,1,39,88,8],[2,1,38,16,104],[3,1,38,24,104]],
}
# ---- the English word shown for each item (<=6 letters, A-Z) ----
WORDS={"Move":"MOVE","Attack":"ATTACK","Magic":"MAGIC","Heal":"HEAL","Order":"ORDER",
       "Summon":"SUMMON",
       "o_fight":"FIGHT","o_attack":"ATTACK","o_defend":"DEFEND","o_move":"MOVE"}

FONT={
'M':["#...#","##.##","#.#.#","#...#","#...#","#...#","#...#"],
'O':[".###.","#...#","#...#","#...#","#...#","#...#",".###."],
'V':["#...#","#...#","#...#","#...#",".#.#.",".#.#.","..#.."],
'E':["#####","#....","#....","####.","#....","#....","#####"],
'A':[".###.","#...#","#...#","#####","#...#","#...#","#...#"],
'T':["#####","..#..","..#..","..#..","..#..","..#..","..#.."],
'C':[".###.","#...#","#....","#....","#....","#...#",".###."],
'K':["#...#","#..#.","#.#..","##...","#.#..","#..#.","#...#"],
'G':[".###.","#...#","#....","#.###","#...#","#...#",".###."],
'I':["#####","..#..","..#..","..#..","..#..","..#..","#####"],
'H':["#...#","#...#","#...#","#####","#...#","#...#","#...#"],
'L':["#....","#....","#....","#....","#....","#....","#####"],
'R':["####.","#...#","#...#","####.","#.#..","#..#.","#...#"],
'D':["####.","#...#","#...#","#...#","#...#","#...#","####."],
'N':["#...#","##..#","#.#.#","#.#.#","#..##","#...#","#...#"],
'S':[".####","#....","#....",".###.","....#","....#","####."],
'U':["#...#","#...#","#...#","#...#","#...#","#...#",".###."],
'P':["####.","#...#","#...#","####.","#....","#....","#...."],
'W':["#...#","#...#","#...#","#.#.#","#.#.#","#.#.#",".#.#."],
'F':["#####","#....","#....","####.","#....","#....","#...."],
'B':["####.","#...#","#...#","####.","#...#","#...#","####."],
'Y':["#...#","#...#",".#.#.","..#..","..#..","..#..","..#.."],
'J':["..###","....#","....#","....#","#...#","#...#",".###."],
'Q':[".###.","#...#","#...#","#...#","#.#.#","#..#.",".##.#"],
'X':["#...#","#...#",".#.#.","..#..",".#.#.","#...#","#...#"],
'Z':["#####","....#","...#.","..#..",".#...","#....","#####"],
' ':[".....",".....",".....",".....",".....",".....","....."],
}

# ---- Menu alphabet: Sans-Bold A-Z, 16x16 per glyph (bit x = column x). --------
# Used for the char-index text menus (prep/deploy screen, and future menus).
# To restyle the menu font, replace these bitmaps (16 rows, 16-bit each).
MENU_ALPHA={
'A':[0x0000,0x0000,0x0000,0x03c0,0x03e0,0x0760,0x0660,0x0670,0x0ff0,0x0ff0,0x0c38,0x1c18,0x181c,0x0000,0x0000,0x0000],
'B':[0x0000,0x0000,0x0000,0x0ff8,0x0e18,0x0e18,0x07f8,0x0ff8,0x1c18,0x1c18,0x1c18,0x0ff8,0x07f8,0x0000,0x0000,0x0000],
'C':[0x0000,0x0000,0x0000,0x0ff0,0x1c78,0x1838,0x0018,0x0018,0x0018,0x1838,0x1c78,0x0ff0,0x07e0,0x0000,0x0000,0x0000],
'D':[0x0000,0x0000,0x0000,0x0ff8,0x0e18,0x1c18,0x1c18,0x1c18,0x1c18,0x1c18,0x0e18,0x0ff8,0x03f8,0x0000,0x0000,0x0000],
'E':[0x0000,0x0000,0x0000,0x1ff0,0x0030,0x0030,0x0ff0,0x0ff0,0x0030,0x0030,0x0030,0x1ff0,0x1ff0,0x0000,0x0000,0x0000],
'F':[0x0000,0x0000,0x0000,0x0ff0,0x0030,0x0030,0x0ff0,0x0ff0,0x0030,0x0030,0x0030,0x0030,0x0030,0x0000,0x0000,0x0000],
'G':[0x0000,0x0000,0x0000,0x1ff0,0x1c78,0x0038,0x0018,0x3e18,0x3e18,0x3838,0x3878,0x1ff0,0x07e0,0x0000,0x0000,0x0000],
'H':[0x0000,0x0000,0x0000,0x1c18,0x1c18,0x1c18,0x1ff8,0x1ff8,0x1c18,0x1c18,0x1c18,0x1c18,0x1c18,0x0000,0x0000,0x0000],
'I':[0x0000,0x0000,0x0000,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0000,0x0000,0x0000],
'J':[0x0000,0x0000,0x0000,0x0f80,0x0e00,0x0e00,0x0e00,0x0e00,0x0e00,0x0e00,0x0e70,0x07e0,0x03c0,0x0000,0x0000,0x0000],
'K':[0x0000,0x0000,0x0000,0x0e18,0x0718,0x0398,0x01f8,0x01f8,0x03b8,0x0718,0x0e18,0x0e18,0x1c18,0x0000,0x0000,0x0000],
'L':[0x0000,0x0000,0x0000,0x0030,0x0030,0x0030,0x0030,0x0030,0x0030,0x0030,0x0030,0x0ff0,0x0ff0,0x0000,0x0000,0x0000],
'M':[0x0000,0x0000,0x0000,0x3878,0x3c78,0x3c78,0x3cf8,0x36d8,0x36d8,0x3798,0x3398,0x3398,0x3318,0x0000,0x0000,0x0000],
'N':[0x0000,0x0000,0x0000,0x1c78,0x1c78,0x1cf8,0x1cd8,0x1dd8,0x1d98,0x1f18,0x1f18,0x1e18,0x1e18,0x0000,0x0000,0x0000],
'O':[0x0000,0x0000,0x0000,0x0ff0,0x1c78,0x3838,0x3818,0x3818,0x3818,0x3838,0x1c78,0x0ff0,0x07e0,0x0000,0x0000,0x0000],
'P':[0x0000,0x0000,0x0000,0x1ff0,0x1c30,0x1c30,0x1ff0,0x0ff0,0x0030,0x0030,0x0030,0x0030,0x0030,0x0000,0x0000,0x0000],
'Q':[0x0000,0x07e0,0x0ff0,0x1c78,0x3838,0x3818,0x3818,0x3818,0x3838,0x1c78,0x0ff0,0x07e0,0x0380,0x1f00,0x1e00,0x0000],
'R':[0x0000,0x0000,0x0000,0x0ff8,0x1c18,0x1c18,0x0ff8,0x07f8,0x0718,0x0618,0x0e18,0x1c18,0x1c18,0x0000,0x0000,0x0000],
'S':[0x0000,0x0000,0x0000,0x0ff0,0x1c70,0x0070,0x03f0,0x0fe0,0x1e00,0x1800,0x1c30,0x1ff0,0x07e0,0x0000,0x0000,0x0000],
'T':[0x0000,0x0000,0x0000,0x1ff8,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0180,0x0000,0x0000,0x0000],
'U':[0x0000,0x0000,0x0000,0x1c18,0x1c18,0x1c18,0x1c18,0x1c18,0x1c18,0x1c38,0x0e38,0x0ff0,0x03e0,0x0000,0x0000,0x0000],
'V':[0x0000,0x0000,0x0000,0x1830,0x1c30,0x0c70,0x0c60,0x0e60,0x06e0,0x06c0,0x07c0,0x0380,0x0380,0x0000,0x0000,0x0000],
'W':[0x0000,0x0000,0x0000,0x71c7,0x73c6,0x33e6,0x3366,0x3b6e,0x3b6c,0x1e7c,0x1e3c,0x1e3c,0x1e38,0x0000,0x0000,0x0000],
'X':[0x0000,0x0000,0x0000,0x0c70,0x0e60,0x06c0,0x07c0,0x0380,0x07c0,0x06e0,0x0e60,0x1c70,0x1838,0x0000,0x0000,0x0000],
'Y':[0x0000,0x0000,0x0000,0x1c70,0x0e60,0x07e0,0x07c0,0x0380,0x0380,0x0380,0x0380,0x0380,0x0380,0x0000,0x0000,0x0000],
'Z':[0x0000,0x0000,0x0000,0x0ff0,0x0e00,0x0700,0x0380,0x01c0,0x00c0,0x0060,0x0070,0x0ff8,0x0ff8,0x0000,0x0000,0x0000],
}

# colour indices in the command-menu palette (clut 0x7804):
#   1 = white (letter body)   3 = near-black (outline/shadow)
WHITE=1
OUTLINE=3

# ======================================================================
#  Battle-forecast font  (IMG.DAT blob 342)
# ----------------------------------------------------------------------
#  The vs / battle-forecast screen draws unit class names with its OWN
#  renderer (EXE 0x80055610 -> glyph drawer 0x800554bc), which copies 8x8
#  glyphs out of a code-indexed font that lives in blob 342 at VRAM
#  (768,0).  Each stored string byte is turned into a cell-code; English
#  letters land on cells 0x41+ which originally hold katakana, so English
#  class names come out as garbled kana.  Fix: paint an English alphabet
#  into those cells.  Cells are 8x8, nibble 1 = glyph, 7 = background.
#  FC_CODE maps each character to the cell the renderer reads for it.
# ======================================================================
FC_BLOB = 342
FC_CODE = {
 'A':0x41,'B':0x42,'C':0x43,'D':0x44,'E':0x45,'F':0x46,'G':0x47,'H':0x48,
 'I':0x49,'J':0x4a,'K':0x4b,'L':0x4c,'M':0x4d,'N':0x4e,'O':0x4f,'P':0x50,
 'Q':0x51,'R':0x52,'S':0x53,'T':0x54,'U':0x55,'V':0x56,'W':0x57,'X':0x58,
 'Y':0x59,'Z':0x5a,
 'a':0x5b,'b':0x5c,'c':0x5d,'d':0x5e,'e':0x5f,'f':0x60,'g':0x61,'h':0x62,
 'i':0x63,'j':0x64,'k':0x65,'l':0x66,'m':0x4a,'n':0x20,'o':0x6e,'p':0x72,
 'q':0x73,'r':0x74,'s':0x75,'t':0x76,'u':0x77,'v':0x78,'w':0x79,'x':0x7a,
 'y':0x6c,'z':0x6f,
}   # NOTE: m & J share cell 0x4a; n shares the attack-"Range" R cell 0x20.

# lowercase 5x7 glyphs (uppercase reuse FONT above)
FC_LOWER={
'a':[".....",".....",".###.","....#",".####","#...#",".####"],
'b':["#....","#....","####.","#...#","#...#","#...#","####."],
'c':[".....",".....",".####","#....","#....","#....",".####"],
'd':["....#","....#",".####","#...#","#...#","#...#",".####"],
'e':[".....",".....",".###.","#...#","#####","#....",".###."],
'f':["..##.",".#...","#####",".#...",".#...",".#...",".#..."],
'g':[".....",".####","#...#","#...#",".####","....#",".###."],
'h':["#....","#....","####.","#...#","#...#","#...#","#...#"],
'i':["..#..",".....","..#..","..#..","..#..","..#..","..#.."],
'j':["...#.",".....","...#.","...#.","...#.","#..#.",".##.."],
'k':["#....","#....","#..#.","#.#..","##...","#.#..","#..#."],
'l':["..#..","..#..","..#..","..#..","..#..","..#..","..#.."],
'm':[".....",".....","##.#.","#.#.#","#.#.#","#.#.#","#.#.#"],
'n':[".....",".....","####.","#...#","#...#","#...#","#...#"],
'o':[".....",".....",".###.","#...#","#...#","#...#",".###."],
'p':[".....","####.","#...#","#...#","####.","#....","#...."],
'q':[".....",".####","#...#","#...#",".####","....#","....#"],
'r':[".....",".....","#.##.","##..#","#....","#....","#...."],
's':[".....",".....",".####","#....",".###.","....#","####."],
't':[".#...",".#...","####.",".#...",".#...",".#..#","..##."],
'u':[".....",".....","#...#","#...#","#...#","#..##",".##.#"],
'v':[".....",".....","#...#","#...#","#...#",".#.#.","..#.."],
'w':[".....",".....","#...#","#.#.#","#.#.#","#.#.#",".#.#."],
'x':[".....",".....","#...#",".#.#.","..#..",".#.#.","#...#"],
'y':[".....","#...#","#...#","#...#",".####","....#",".###."],
'z':[".....",".....","#####","...#.","..#..",".#...","#####"],
}
def _rows8(bmp):
    """5x7 '#'/'.' bitmap -> 8x8 int grid, glyph placed at column 1."""
    out=[]
    for r in range(8):
        if r<len(bmp):
            line=bmp[r]
            row=[0]+[1 if (c<len(line) and line[c]=='#') else 0 for c in range(5)]+[0,0]
        else: row=[0]*8
        out.append(row[:8])
    return out
def _paint_forecast(grid):
    """Paint A-Z then a-z into blob-342 cells (lowercase wins shared cells)."""
    def put(code,bmp):
        g8=_rows8(bmp); col=code&0xf; row=code>>4
        for yy in range(8):
            for xx in range(8):
                grid[row*8+yy][col*8+xx]= 1 if g8[yy][xx] else 7
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ": put(FC_CODE[ch],FONT[ch])
    for ch in "abcdefghijklmnopqrstuvwxyz": put(FC_CODE[ch],FC_LOWER[ch])

# ----------------------------------------------------------------------
#  Attack-screen spell-type label 魔法 -> "Magic"  (IMG.DAT blobs 339,340,
#  two 16x16 kanji graphics drawn side by side).  "Magic" is drawn across
#  the combined 32x16 area and split back into the two blobs.
# ----------------------------------------------------------------------
MAGIC_BLOBS=(339,340)
def _paint_magic(g339,g340):
    canvas=[[7]*32 for _ in range(16)]            # bg=7
    x=1
    for ch in "Magic":
        bmp=FONT[ch] if ch.isupper() else FC_LOWER[ch]
        for r in range(7):
            line=bmp[r]
            for c in range(5):
                if c<len(line) and line[c]=='#': canvas[4+r][x+c]=1
        x+=6
    for y in range(16):
        for xx in range(16):
            g339[y][xx]=canvas[y][xx]; g340[y][xx]=canvas[y][16+xx]

def _render(word,white=WHITE,outline=OUTLINE):
    canvas=[[0]*32 for _ in range(16)]
    sp=1 if len(word)<=5 else 0
    wpx=len(word)*5+sp*(len(word)-1)
    x=max(0,(32-wpx)//2); y0=4
    for ch in word:
        g=FONT.get(ch)
        if g is None: raise SystemExit("No pixel glyph for %r - add it to FONT."%ch)
        for r in range(7):
            for c in range(5):
                if g[r][c]=='#' and 0<=x+c<32: canvas[y0+r][x+c]=white
        x+=5+sp
    # 8-connected dark outline around every white pixel (for legibility)
    if outline is not None:
        src=[row[:] for row in canvas]
        for yy in range(16):
            for xx in range(32):
                if src[yy][xx]!=white:
                    near=False
                    for dy in (-1,0,1):
                        for dx in (-1,0,1):
                            ny,nx=yy+dy,xx+dx
                            if 0<=ny<16 and 0<=nx<32 and src[ny][nx]==white: near=True
                    if near: canvas[yy][xx]=outline
    return canvas

# ======================================================================
#  Latin letters for text menus (painted into blob 39; index 0xa6='A'..0xbb='V')
#  and the prep/deploy screen labels (EXE label-record table).
# ======================================================================
LETTER_BASE=0xa6                       # 'A'  (A..V are the 22 free font cells)
PREP_TABLE_OFF=0x6a348                 # file offset of the label table in LANG1.EXE
# prep/deploy screen: each label is a compact word painted across TRULY-BLANK
# font tiles (the 0xa6+ pool; no other menu references these indices), matching
# the command-ring / equip style.  (Do NOT use low kanji indices here - those
# are real glyphs used by other menus and will bleed into them.)
PREP=[([0xa6,0xa7],"TROOPS"),   # 兵士配属
      ([0xa8,0xa9],"EQUIP"),    # アイテム装備
      ([0xaa,0xab],"PLACE"),    # 指揮官配置
      ([0xac,0xad],"SORTIE")]   # 出撃

# in-battle system/pause menu: editable 6-byte-record table in LANG1.EXE.
SYS_TABLE_OFF=0xc10                      # file offset of 0x80010410
SYSTEM=[([0xae,0xaf],"SAVE"),      # セーブ
        ([0xb0,0xb1],"LOAD"),      # ロード
        ([0xb2,0xb3,0xb4],"VICTORY"), # 勝利条件
        ([0xb5,0xb6],"CONFIG"),    # ゲーム設定
        ([0xb7],"END")]            # フェイズ終了  (END fits one tile; frees 0xb8 for VOICES)

# config submenu: setting-NAME records live at individual offsets in LANG1.EXE
# (values 高速/通常 are handled in-place via COMPOUNDS above).  (file_off, cells, word)
CONFIG=[(0x0bd4,[0xb9,0xba],"SPEED"),    # ゲーム設定 -> game speed
        (0x0be0,[0xbb,0xbc],"SCREEN"),   # 表示設定  -> display speed
        (0x0bec,[0xbd,0xbe],"COMBAT"),   # 戦闘シーン -> battle scene
        (0x0bf8,[0xb8,0xbf],"VOICES")]   # PCM -> VOICES, compact on freed 0xb8 + spare 0xbf
                                         # (NOT the P/C/M tiles, so banners stay intact)

# A character (index N) is drawn from 4 consecutive font tiles s1+0..3
# (s1 = 0x100 + N*4), folded onto screen as 2x2: TL=+0, TR=+1, BL=+2, BR=+3.
def _tinfo(tile):                      # tile number -> (blob, local x, local y)
    col=(tile&0xf)|(16 if tile&0x100 else 0); row=((tile&0xf0)>>4)|(16 if tile&0x200 else 0)
    b={(0,0):0,(1,0):37,(0,1):38,(1,1):39}[(1 if col>=16 else 0,1 if row>=16 else 0)]
    return b,(col%16)*8,(row%16)*8
def _char_subtiles(N):
    s1=0x100+N*4
    return [_tinfo(s1+k) for k in range(4)]

def _letter_index(ch):
    if ch==' ': return 0x70
    if 'A'<=ch<='Z': return LETTER_BASE+(ord(ch)-ord('A'))
    raise SystemExit("letter %r unavailable for menus (only A-Z)"%ch)

def _paint_letters(grids):
    quad=[(0,0),(8,0),(0,8),(8,8)]     # TL,TR,BL,BR source in the 16x16 glyph
    for i in range(26):                # full A-Z
        ch=chr(ord('A')+i); subs=_char_subtiles(LETTER_BASE+i)
        rows=MENU_ALPHA[ch]
        lg=[[(rows[y]>>x)&1 for x in range(16)] for y in range(16)]
        for k,(sx,sy) in enumerate(quad):
            b,lx,ly=subs[k]
            for yy in range(8):
                for xx in range(8):           # full overwrite (idempotent on re-runs)
                    grids[b][ly+yy][lx+xx]=WHITE if lg[sy+yy][sx+xx] else 0

# --- Compound-word menus: repaint the kanji tiles in place with an English word
#     spread across the item's cells (the Japanese kanji aren't needed in an
#     English build).  Each entry: [char indices that form the word] -> word.
COMPOUNDS=[
    ([0x04,0x05],"EQUIP"),   # 装備  (equip submenu + header)
    ([0x15,0x16],"BUY"),     # 購入  (buy)
    ([0x17,0x18],"SELL"),    # 売却  (sell)
    ([0x39,0x37],"FAST"),    # 高速  (config value: fast speed)
    ([0x3a,0x3b],"NORMAL"),  # 通常  (config value: normal speed)
    # NOTE: config "PCM"->"VOICES" is NOT done here.  Repainting the P/C/M letter
    # tiles (0x71,0x6d,0x6f) corrupts the phase/scenario banners, which reuse those
    # Latin letters.  Instead the audio record is repointed to native V,O,I,C,E,S
    # tiles (see AUDIO_REC_OFF / _patch_exe_labels) with no tile repaint.
]
def _paint_compounds(grids):
    quad=[(0,0),(8,0),(0,8),(8,8)]
    for indices,word in COMPOUNDS+PREP+SYSTEM+[(c,w) for _,c,w in CONFIG]:
        W=len(indices)*16
        canvas=[[0]*W for _ in range(16)]
        sp=1 if len(word)*6-1<=W else 0    # drop letter spacing if it won't fit
        wpx=len(word)*5+sp*(len(word)-1); x=max(0,(W-wpx)//2)
        for ch in word:
            g=FONT[ch]
            for r in range(7):
                for c in range(5):
                    if g[r][c]=='#' and 0<=x+c<W: canvas[4+r][x+c]=WHITE
            x+=5+sp
        for i,idx in enumerate(indices):
            subs=_char_subtiles(idx)
            for k,(sx,sy) in enumerate(quad):
                b,lx,ly=subs[k]
                for yy in range(8):
                    for xx in range(8):
                        grids[b][ly+yy][lx+xx]=canvas[sy+yy][i*16+sx+xx]

def _table_bytes(records):
    out=bytearray()
    for cells,word in records:
        r=list(cells)+[0x70]*(6-len(cells))
        out+=bytes(r[:6])
    return bytes(out)

def _patch_exe_labels(bin_path):
    with open(bin_path,'rb') as f:
        lba,size=_find(f,'LANG1.EXE')
    with open(bin_path,'r+b') as f:
        writes=[(PREP_TABLE_OFF,_table_bytes(PREP)),
                (SYS_TABLE_OFF,_table_bytes(SYSTEM))]
        for off,cells,word in CONFIG:           # config: one 6-byte record each
            writes.append((off,bytes((list(cells)+[0x70]*(6-len(cells)))[:6])))
        for off,data in writes:
            so=off%2048
            if so+len(data)>2048: raise SystemExit("label table crosses a sector boundary")
            sec=lba+off//2048
            f.seek(sec*SEC); s=bytearray(f.read(SEC))
            s[DOFF+so:DOFF+so+len(data)]=data
            fix_form1(s); f.seek(sec*SEC); f.write(s)
    print("Prep screen: "+" / ".join(w for _,w in PREP))
    print("System menu: "+" / ".join(w for _,w in SYSTEM))
    print("Config menu: "+" / ".join(w for _,_,w in CONFIG)+" + FAST/NORMAL")

def apply(bin_path):
    for w in WORDS.values():
        if len(w)>6: raise SystemExit("Word %r is longer than 6 letters."%w)
    with open(bin_path,'rb') as f:
        lba,size=_find(f,'IMG.DAT')
        nsec=(size+2047)//2048
        data=bytearray()
        for i in range(nsec): data+=_rs(f,lba+i)
    img=bytes(data[:size])
    offs=_offs(img)
    grids={b:_to_grid(decompress(img,offs[b])) for b in (37,38,39)}
    # paint (white letters, dark outline)
    for nm,tiles in LAYOUT.items():
        canvas=_render(WORDS[nm])
        for cx,cy,b,lu,lv in tiles:
            for yy in range(8):
                for xx in range(8):
                    grids[b][lv+yy][lu+xx]=canvas[cy*8+yy][cx*8+xx]
    _paint_compounds(grids)            # paint English words (prep/equip/shop) onto tiles
    edits={b:_from_grid(decompress(img,offs[b]),grids[b]) for b in (37,38,39)}
    # battle-forecast font: English class names (blob 342)
    g342=_to_grid(decompress(img,offs[FC_BLOB]))
    _paint_forecast(g342)
    edits[FC_BLOB]=_from_grid(decompress(img,offs[FC_BLOB]),g342)
    # attack-screen spell-type label 魔法 -> "Magic" (blobs 339,340)
    g339=_to_grid(decompress(img,offs[MAGIC_BLOBS[0]]))
    g340=_to_grid(decompress(img,offs[MAGIC_BLOBS[1]]))
    _paint_magic(g339,g340)
    edits[MAGIC_BLOBS[0]]=_from_grid(decompress(img,offs[MAGIC_BLOBS[0]]),g339)
    edits[MAGIC_BLOBS[1]]=_from_grid(decompress(img,offs[MAGIC_BLOBS[1]]),g340)
    new_img=_rebuild(img,edits)
    if len(new_img)>size:
        raise SystemExit("Rebuilt graphics are %d bytes but only %d fit - NOTHING CHANGED."%(len(new_img),size))
    # verify our edit survives a decode round-trip before touching the disc
    v_off=_offs(new_img)
    for b in (37,38,39,FC_BLOB)+MAGIC_BLOBS:
        if decompress(new_img,v_off[b])!=edits[b]:
            raise SystemExit("Internal check failed (blob %d) - NOTHING CHANGED."%b)
    padded=new_img+b'\x00'*(nsec*2048-len(new_img))
    with open(bin_path,'r+b') as f:
        for i in range(nsec):
            f.seek((lba+i)*SEC); sec=bytearray(f.read(SEC))
            sec[DOFF:DOFF+2048]=padded[i*2048:(i+1)*2048]
            fix_form1(sec); f.seek((lba+i)*SEC); f.write(sec)
    _patch_exe_labels(bin_path)         # prep/deploy screen labels (edits LANG1.EXE)
    print("Applied.  Command ring is now: "+" / ".join(WORDS[k] for k in ("Move","Attack","Magic","Heal","Order")))
    print("IMG.DAT %d -> %d bytes (%d free).  Cold-boot to see it."%(size,len(new_img),size-len(new_img)))

def main():
    if len(sys.argv)!=3 or sys.argv[1]!='apply':
        print(__doc__); sys.exit(1)
    apply(sys.argv[2])

if __name__=='__main__':
    main()
