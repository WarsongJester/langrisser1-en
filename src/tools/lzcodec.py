"""Langrisser I LZ codec.
Decoder reverse-engineered from LANG1.EXE 0x80011ba4 (+ bit readers 0x80011990 /
0x800119ec / 0x80011a54, copy 0x80011acc).

Token grammar (MSB-first bits):
  1 1            + 8 bits      -> literal byte
  1 0 0          + 4 bits      -> literal byte (value 0..15)
  1 0 1 0 0                    -> literal 0x10
  1 0 1 0 1                    -> literal 0x30
  1 0 1 1 0                    -> literal 0x80
  1 0 1 1 1                    -> literal 0xFF
  0 0            + 4bit dist   -> copy len 1   (dist 0 => 16)
  0 1 0          + 4bit dist   -> copy len 2   (dist 0 => 16)
  0 1 1 0        + 4bit dist   -> copy len 3   (dist 0 => 16)
  0 1 1 1 0      + 8bit dist   -> copy len 2   (dist 0 => 256)
  0 1 1 1 1 0    + 8bit dist   -> copy len 3   (dist 0 => 256)
  0 1 1 1 1 1 0  + 8bit dist   -> copy len 4   (dist 0 => 256)
  0 1 1 1 1 1 1 0 + 4bit L + 8bit dist -> copy len L+5 (5..20)
  0 1 1 1 1 1 1 1              -> END
copy(dist,len) reads from out_ptr-dist forward, byte by byte (overlap allowed).

The bit readers have a quirk faithfully reproduced here: an 8-bit read while the
bit buffer is byte-aligned consumes a WHOLE fresh byte (bypassing the buffer).
"""

# ---------------- reference decoder (exact port of the ASM) ----------------
class Reader:
    def __init__(self, data, pos=0):
        self.d=data; self.p=pos; self.cnt=8; self.buf=0
    def bit(self):
        if self.cnt==8:
            self.buf=self.d[self.p]; self.p+=1; self.cnt=0
        self.cnt+=1
        r=1 if (self.buf & 0x80) else 0
        self.buf=(self.buf<<1)&0xFF
        return r
    def bits8(self):
        c=self.cnt
        if c==8:
            v=self.d[self.p]; self.p+=1; self.buf=0
            return v
        n=self.d[self.p]; self.p+=1
        v=(self.buf + (n >> (8-c))) & 0xFF
        self.buf=(n<<c)&0xFF
        return v
    def bits4(self):
        c=self.cnt
        if c<5:
            v=(self.buf>>4)&0xF
            self.cnt=c+4
            self.buf=(self.buf<<4)&0xFF
            return v
        n=self.d[self.p]; self.p+=1
        v=((self.buf>>4) + (n >> (12-c))) & 0xF
        self.cnt=c-4
        self.buf=(n<<(c-4))&0xFF
        return v

def decompress(data, pos=0):
    r=Reader(data,pos); out=bytearray()
    def copy(dist,ln):
        # NOTE: caller resolves 0 (4-bit dist -> 16, 8-bit dist -> 256)
        s=len(out)-dist
        for i in range(ln):
            out.append(out[s+i] if 0<=s+i<len(out) else 0)
    while True:
        if r.bit():                       # literal
            if r.bit(): out.append(r.bits8())
            elif not r.bit(): out.append(r.bits4())
            else:
                out.append({(0,0):0x10,(0,1):0x30,(1,0):0x80,(1,1):0xFF}[(r.bit(),r.bit())])
        else:                             # match
            d4=lambda v: v if v else 16          # helper 0x80011b28
            d8=lambda v: v if v else 256          # copy 0x80011acc
            if not r.bit(): copy(d4(r.bits4()),1)
            elif not r.bit(): copy(d4(r.bits4()),2)
            elif not r.bit(): copy(d4(r.bits4()),3)
            elif not r.bit(): copy(d8(r.bits8()),2)
            elif not r.bit(): copy(d8(r.bits8()),3)
            elif not r.bit(): copy(d8(r.bits8()),4)
            elif not r.bit():
                L=r.bits4()+5; copy(d8(r.bits8()),L)
            else: break
    return bytes(out)

# ---------------- writer mirroring the reader's state machine ----------------
class Writer:
    def __init__(self):
        self.out=bytearray(); self.cnt=8; self.idx=-1
    def bit(self,b):
        if self.cnt==8:
            self.out.append(0); self.idx=len(self.out)-1; self.cnt=0
        if b: self.out[self.idx] |= 0x80>>self.cnt
        self.cnt+=1
    def bits8(self,v):
        v&=0xFF; c=self.cnt
        if c==8:
            self.out.append(v)            # aligned: whole fresh byte
            return
        hi=8-c
        self.out[self.idx] |= (v>>c) & ((1<<hi)-1)   # top (8-c) bits into current byte
        self.out.append(((v<<hi)&0xFF))              # low c bits at top of new byte
        self.idx=len(self.out)-1                      # cnt unchanged
    def bits4(self,v):
        v&=0xF; c=self.cnt
        if c<5:
            self.out[self.idx] |= v<<(4-c) if c<=4 else 0
            if c>4: raise AssertionError
            self.cnt=c+4
            return
        avail=8-c                                    # bits left in current byte (<=3)
        self.out[self.idx] |= (v>>(4-avail)) & ((1<<avail)-1)
        rem=4-avail
        self.out.append(((v & ((1<<rem)-1)) << (8-rem)) & 0xFF)
        self.idx=len(self.out)-1
        self.cnt=c-4
    def data(self): return bytes(self.out)

SPECIAL={0x10:(0,0),0x30:(0,1),0x80:(1,0),0xFF:(1,1)}
def lit_cost(b):
    if b in SPECIAL: return 5
    if b<16: return 7
    return 10
def emit_lit(w,b):
    if b in SPECIAL:
        a,c=SPECIAL[b]; w.bit(1);w.bit(0);w.bit(1);w.bit(a);w.bit(c)
    elif b<16:
        w.bit(1);w.bit(0);w.bit(0); w.bits4(b)
    else:
        w.bit(1);w.bit(1); w.bits8(b)
def emit_match(w,dist,ln):
    d4 = dist if dist<16 else (0 if dist==16 else None)
    if ln==1 and d4 is not None: w.bit(0);w.bit(0); w.bits4(d4); return
    if ln==2 and d4 is not None: w.bit(0);w.bit(1);w.bit(0); w.bits4(d4); return
    if ln==3 and d4 is not None: w.bit(0);w.bit(1);w.bit(1);w.bit(0); w.bits4(d4); return
    d8 = dist & 0xFF                      # 256 -> 0
    if ln==2: w.bit(0);w.bit(1);w.bit(1);w.bit(1);w.bit(0); w.bits8(d8); return
    if ln==3: w.bit(0);w.bit(1);w.bit(1);w.bit(1);w.bit(1);w.bit(0); w.bits8(d8); return
    if ln==4: w.bit(0);w.bit(1);w.bit(1);w.bit(1);w.bit(1);w.bit(1);w.bit(0); w.bits8(d8); return
    for b in (0,1,1,1,1,1,1,0): w.bit(b)
    w.bits4(ln-5); w.bits8(d8)
def match_cost(dist,ln):
    small = dist<=16
    if ln==1: return 6 if small else None
    if ln==2: return 7 if small else 13
    if ln==3: return 8 if small else 14
    if ln==4: return 15
    if 5<=ln<=20: return 20
    return None

def compress(data):
    n=len(data)
    INF=float('inf')
    cost=[INF]*(n+1); cost[n]=8      # END token
    choice=[None]*(n+1)
    for i in range(n-1,-1,-1):
        b=data[i]
        best=lit_cost(b)+cost[i+1]; ch=('L',b)
        maxd=min(256,i)
        for d in range(1,maxd+1):
            # longest match at distance d (overlap allowed)
            L=0
            while L<20 and i+L<n and data[i+L]==data[i+L-d]: L+=1
            if L==0: continue
            cands=[1,2,3,4]
            if L>=5: cands.append(L)
            for l in cands:
                if l>L: continue
                c=match_cost(d,l)
                if c is None: continue
                tot=c+cost[i+l]
                if tot<best: best=tot; ch=('M',d,l)
        cost[i]=best; choice[i]=ch
    w=Writer(); i=0
    while i<n:
        ch=choice[i]
        if ch[0]=='L': emit_lit(w,ch[1]); i+=1
        else: emit_match(w,ch[1],ch[2]); i+=ch[2]
    for b in (0,1,1,1,1,1,1,1): w.bit(b)   # END
    return w.data()
