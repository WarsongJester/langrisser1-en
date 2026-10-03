#!/usr/bin/env python3
"""
Langrisser I (PSX) English text editor
======================================
Edit the in-game UNIT/CHARACTER NAMES and CLASS NAMES yourself, then re-insert
them straight into the disc image. Self-contained: no other files needed.

USAGE
-----
  1) Export the current English text to an editable file:
        python lang1_textedit.py export "Langrisser I & II (English WIP) (Track 1).bin" strings.txt

  2) Open strings.txt in any text editor, fix the text after each '='.
     (Lines starting with '#' are comments/help and are ignored.)

  3) Re-insert your edits back into the disc:
        python lang1_textedit.py apply  "Langrisser I & II (English WIP) (Track 1).bin" strings.txt

     The tool checks that everything fits and that every character is drawable
     BEFORE it writes anything. If something is too long or uses an unsupported
     character, it tells you and makes NO changes.

NOTES
-----
* Always keep a backup copy of your .bin before applying.
* Class names appear on BOTH the bottom bar and the status box (shared text).
* Use a plain period '.' for abbreviations (e.g. "G.Dragon").
* Allowed characters: A-Z a-z 0-9  space . , ! ? ' " - ( ) : / + and common
  accented letters (a, e, o, u with accents, n-tilde, etc.).
* After applying, cold-boot the game (do NOT load a save-state) so it reloads.
"""

import sys, struct

# ---------------------------------------------------------------- layout
LOAD      = 0x80010000
EXE_LBA   = 83
EXE_SECS  = 223
SECSIZE   = 2352
DATA_OFF  = 24            # user data offset inside a MODE2/2352 sector
HDR       = 2048          # PSX-EXE header

CHAR_TABLE = 0x8007a940                       # unit/character name pointer table
CHAR_POOL  = (0x8007df00, 0x8007e200)         # where name strings are stored (repacked)

CLASS_TABLE = 0x8007a4cc                       # class name pointer table
CLASS_POOLS = [(0x8007a334, 0x8007a4cc),       # cluster A
               (0x8007e5d8, 0x8007e8c4)]       # cluster B

TBL16 = 0x80077eb8        # halfword decode table (read from the EXE)
PERIOD_BYTE = 0xa6        # byte used for '.'  (maps to the period glyph in the font)

# ---------------------------------------------------------------- charmap
CHARMAP = {" ":84,"0":94,"1":85,"2":86,"3":87,"4":88,"5":89,"6":90,"7":91,"8":92,"9":93,
"A":0,"B":1,"C":2,"D":3,"E":4,"F":5,"G":6,"H":7,"I":8,"J":9,"K":10,"L":11,"M":12,"N":13,
"O":14,"P":15,"Q":16,"R":17,"S":18,"T":19,"U":20,"V":21,"W":22,"X":23,"Y":24,"Z":25,
"a":26,"b":27,"c":28,"d":29,"e":30,"f":31,"g":32,"h":33,"i":34,"j":35,"k":36,"l":37,
"m":54,"n":73,"o":74,"p":75,"q":76,"r":77,"s":78,"t":79,"u":80,"v":81,"w":82,"x":83,
"y":108,"z":117,"_":154,"!":38,'"':39,"#":40,"$":41,"%":42,"&":43,"'":44,"(":45,")":46,
"*":47,"+":48,",":49,"-":50,".":51,"/":52,":":53,";":55,"<":56,"=":57,">":58,"?":59,
"@":60,"[":61,"\\":62,"]":63,"^":64,"`":65,"{":66,"|":67,"}":68,"~":69,"ö":70,"é":71,
"ü":72,"ä":95,"ë":96,"ï":97,"á":98,"í":99,"ó":100,"ú":101,"è":102,"à":103,"ì":104,
"ò":105,"ù":106,"ê":107,"â":109,"î":110,"ô":111,"û":112,"ñ":113,"å":114,"ç":115,
"Ö":116,"Ü":118,"Ä":119,"É":120,"Å":121,"Ç":122,"Ñ":123}
INV_CHARMAP = {v:k for k,v in CHARMAP.items()}

# ---------------------------------------------------------------- EDC/ECC (CD Mode2 Form1)
_edc_lut=[]
for _i in range(256):
    _e=_i
    for _ in range(8): _e=(_e>>1)^(0xD8018001 if _e&1 else 0)
    _edc_lut.append(_e)
def _edc(data):
    e=0
    for b in data: e=(e>>8)^_edc_lut[(e^b)&0xFF]
    return e
_f=[0]*256; _b=[0]*256
for _i in range(256):
    _j=((_i<<1)^(0x11D if _i&0x80 else 0))&0xFF
    _f[_i]=_j; _b[_i^_j]=_i
def _wpq(addr,data,mc,mn,mm,mi,out,oo):
    size=mc*mn
    for major in range(mc):
        idx=(major>>1)*mm+(major&1); a=0; b=0
        for _ in range(mn):
            t=addr[idx] if idx<4 else data[idx-4]
            idx+=mi
            if idx>=size: idx-=size
            a^=t; b^=t; a=_f[a]
        a=_b[_f[a]^b]; out[oo+major]=a; out[oo+major+mc]=a^b
def fix_form1(sec):
    sec[2072:2076]=struct.pack('<I',_edc(sec[16:2072]))
    addr=bytes(4); data=sec[16:16+2060]; ecc=bytearray(276)
    _wpq(addr,data,86,24,2,86,ecc,0)
    _wpq(addr,bytes(sec[16:16+2060])+bytes(ecc[:172]),52,43,86,88,ecc,172)
    sec[2076:2352]=ecc

# ---------------------------------------------------------------- disc <-> EXE
def read_exe(bin_path):
    with open(bin_path,'rb') as f:
        exe=bytearray()
        for i in range(EXE_SECS):
            f.seek((EXE_LBA+i)*SECSIZE+DATA_OFF)
            exe+=f.read(2048)
    return exe

def write_exe(bin_path, exe):
    data=bytes(exe)+b'\x00'*(EXE_SECS*2048-len(exe))
    with open(bin_path,'r+b') as f:
        for i in range(EXE_SECS):
            f.seek((EXE_LBA+i)*SECSIZE)
            sec=bytearray(f.read(SECSIZE))
            sec[DATA_OFF:DATA_OFF+2048]=data[i*2048:(i+1)*2048]
            fix_form1(sec)
            f.seek((EXE_LBA+i)*SECSIZE)
            f.write(sec)

def fo(v): return HDR+(v-LOAD)

# ---------------------------------------------------------------- decode / encode
def make_codec(exe):
    def tbl16(b): return struct.unpack_from('<H',exe,fo(TBL16)+b*2)[0]
    def real_decode(b):
        if b==0x47: return 0x1d0
        if b==0x20: return 0x54
        if b==0x30: return 0x5e
        if 0x31<=b<=0x39: return b+0x24
        if b<0xb1: return tbl16(b)
        if b<=0xd6: return b-0xb1
        return None
    g2b={}
    for b in range(0x100):
        g=real_decode(b)
        if g is not None and g not in g2b: g2b[g]=b
    def decode(vaddr):
        o=fo(vaddr); s=''
        while 0<=o<len(exe) and exe[o]!=0:
            b=exe[o]
            if b==PERIOD_BYTE: s+='.'
            else:
                g=real_decode(b); s+=INV_CHARMAP.get(g,'?')
            o+=1
        return s
    def encode(text):
        out=bytearray(); bad=[]
        for ch in text:
            if ch=='.': out.append(PERIOD_BYTE); continue
            g=CHARMAP.get(ch)
            if g is None: bad.append(ch); continue
            if g<=0x25: out.append(g+0xb1)
            elif g in g2b: out.append(g2b[g])
            else: bad.append(ch)
        return bytes(out), bad
    return decode, encode

# ---------------------------------------------------------------- table helpers
def read_table(exe, table_addr, lo=0x8007a000, hi=0x8008f000, maxn=300):
    ptrs=[]
    for i in range(maxn):
        p=struct.unpack_from('<I',exe,fo(table_addr)+i*4)[0]
        if not (lo<=p<hi): break
        ptrs.append(p)
    return ptrs

def unique_groups(ptrs):
    """Return (order, groups): order = unique ptrs in first-seen order;
       groups[ptr] = list of table indices sharing it."""
    order=[]; groups={}
    for i,p in enumerate(ptrs):
        if p not in groups: groups[p]=[]; order.append(p)
        groups[p].append(i)
    return order, groups

# ---------------------------------------------------------------- export
def export(bin_path, out_path):
    exe=read_exe(bin_path)
    decode,_=make_codec(exe)
    cptrs=read_table(exe, CHAR_TABLE)
    corder,_=unique_groups(cptrs)
    kptrs=read_table(exe, CLASS_TABLE)
    korder,_=unique_groups(kptrs)
    char_budget=CHAR_POOL[1]-CHAR_POOL[0]-1
    class_budget=sum(hi-lo for lo,hi in CLASS_POOLS)-2
    L=[]
    L.append("# ===================================================================")
    L.append("# LANGRISSER I - English text (unit names & class names)")
    L.append("# Edit the text after each '='. Keep the ID number. '#' lines = help.")
    L.append("# Then run:  python lang1_textedit.py apply <disc.bin> <this file>")
    L.append("#")
    L.append("# Allowed: A-Z a-z 0-9 space . , ! ? ' \" - ( ) : / +  and accents.")
    L.append("# Use '.' for abbreviations. Bottom bar is narrow (~9 chars is safe).")
    L.append("# ===================================================================")
    L.append("")
    L.append("[NAMES]   # unit / character names  (shared pool budget: %d bytes)"%char_budget)
    for idx,p in enumerate(corder):
        L.append("%d = %s"%(idx, decode(p)))
    L.append("")
    L.append("[CLASSES] # class names - shown on bottom bar AND status box")
    L.append("#           (shared pool budget: %d bytes)"%class_budget)
    for idx,p in enumerate(korder):
        L.append("%d = %s"%(idx, decode(p)))
    L.append("")
    with open(out_path,'w',encoding='utf-8') as f:
        f.write("\n".join(L))
    print("Exported %d names and %d classes to %s"%(len(corder),len(korder),out_path))
    print("Edit it, then run:  python lang1_textedit.py apply \"%s\" \"%s\""%(bin_path,out_path))

# ---------------------------------------------------------------- parse edited file
def parse_file(path):
    section=None; names={}; classes={}
    with open(path,'r',encoding='utf-8') as f:
        for ln,raw in enumerate(f,1):
            line=raw.rstrip("\n").rstrip("\r")
            s=line.strip()
            if not s or s.startswith('#'): continue
            up=s.upper()
            if up.startswith('[NAMES]'): section='N'; continue
            if up.startswith('[CLASSES]'): section='C'; continue
            if '=' not in line:
                raise SystemExit("Line %d: expected 'ID = text'  ->  %r"%(ln,line))
            idpart,val=line.split('=',1)
            idpart=idpart.strip()
            if val.startswith(' '): val=val[1:]   # drop only the one separator space
            if not idpart.isdigit():
                raise SystemExit("Line %d: ID must be a number  ->  %r"%(ln,line))
            i=int(idpart)
            if section=='N': names[i]=val
            elif section=='C': classes[i]=val
            else: raise SystemExit("Line %d: text before a [NAMES]/[CLASSES] header"%ln)
    return names, classes

# ---------------------------------------------------------------- apply
def apply(bin_path, in_path):
    exe=read_exe(bin_path)
    decode,encode=make_codec(exe)
    new_names, new_classes = parse_file(in_path)

    errors=[]

    # ----- NAMES: full repack into CHAR_POOL -----
    cptrs=read_table(exe, CHAR_TABLE)
    corder,cgroups=unique_groups(cptrs)
    name_blobs=[]
    for idx,p in enumerate(corder):
        text=new_names.get(idx, decode(p))
        blob,bad=encode(text)
        if bad: errors.append("NAME %d %r: unsupported character(s) %s"%(idx,text,sorted(set(bad))))
        name_blobs.append(blob)
    char_budget=CHAR_POOL[1]-CHAR_POOL[0]
    need=sum(len(b)+1 for b in name_blobs)
    if need>char_budget:
        errors.append("NAMES too long: need %d bytes, only %d available. Shorten some names."%(need,char_budget))

    # ----- CLASSES: full repack into CLASS_POOLS (clusters A + B) -----
    kptrs=read_table(exe, CLASS_TABLE)
    korder,kgroups=unique_groups(kptrs)
    class_blobs=[]
    for idx,p in enumerate(korder):
        text=new_classes.get(idx, decode(p))
        blob,bad=encode(text)
        if bad: errors.append("CLASS %d %r: unsupported character(s) %s"%(idx,text,sorted(set(bad))))
        class_blobs.append(blob)
    # pack greedily into the clusters
    class_budget=sum(hi-lo for lo,hi in CLASS_POOLS)
    need_c=sum(len(b)+1 for b in class_blobs)
    if need_c>class_budget:
        errors.append("CLASSES too long: need %d bytes, only %d available. Shorten some classes."%(need_c,class_budget))

    if errors:
        print("NOTHING WAS CHANGED - please fix these first:\n")
        for e in errors: print("  * "+e)
        sys.exit(1)

    need_n=need   # names total (bytes)
    # ---- write NAMES pool + pointers ----
    addr=CHAR_POOL[0]; newaddr=[]
    for b in name_blobs:
        newaddr.append(addr)
        exe[fo(addr):fo(addr)+len(b)+1]=b+b'\x00'
        addr+=len(b)+1
    for a in range(fo(addr),fo(CHAR_POOL[1])): exe[a]=0     # clear leftover
    for uidx,p in enumerate(corder):
        for ti in cgroups[p]:
            struct.pack_into('<I',exe,fo(CHAR_TABLE)+ti*4,newaddr[uidx])

    # ---- write CLASSES pool(s) + pointers ----
    clusters=list(CLASS_POOLS)
    ci=0; addr=clusters[0][0]; newaddr=[]
    for b in class_blobs:
        need=len(b)+1
        # advance to a cluster that can hold this string
        while addr+need>clusters[ci][1]:
            # zero remainder of this cluster, move to next
            for a in range(fo(addr),fo(clusters[ci][1])): exe[a]=0
            ci+=1; addr=clusters[ci][0]
        newaddr.append(addr)
        exe[fo(addr):fo(addr)+need]=b+b'\x00'
        addr+=need
    for a in range(fo(addr),fo(clusters[ci][1])): exe[a]=0
    for uidx,p in enumerate(korder):
        for ti in kgroups[p]:
            struct.pack_into('<I',exe,fo(CLASS_TABLE)+ti*4,newaddr[uidx])

    write_exe(bin_path, exe)
    print("Applied: %d names (%d bytes) + %d classes (%d bytes) -> %s"%(
        len(corder),need_n,len(korder),need_c,bin_path))
    print("Cold-boot the game (no save-state) to see the changes.")

# ---------------------------------------------------------------- main
def main():
    if len(sys.argv)!=4 or sys.argv[1] not in ('export','apply'):
        print(__doc__); sys.exit(1)
    mode,binp,txtp=sys.argv[1],sys.argv[2],sys.argv[3]
    if mode=='export': export(binp,txtp)
    else: apply(binp,txtp)

if __name__=='__main__':
    main()
