#!/usr/bin/env python3
"""
Langrisser I (PSX) dialogue / script editor
===========================================
Edit the in-game DIALOGUE and story text yourself, then re-insert it into the
disc image. Self-contained: no other files needed.

USAGE
-----
  1) Export the current English script to an editable file:
        python lang1_dialogue.py export "Langrisser I & II (English WIP) (Track 1).bin" script.txt

  2) Open script.txt in a text editor. Each line is ONE in-game message:
        [12] Some line of dialogue.{8}A second line.
     Edit the text. KEEP the [number] at the start and KEEP the {codes}.
     Lines starting with '#' or '@@' are headers/help and are ignored.

  3) Re-insert your edits:
        python lang1_dialogue.py apply  "Langrisser I & II (English WIP) (Track 1).bin" script.txt

     It checks that everything fits and re-encodes correctly BEFORE writing.
     If a block is too big or a character can't be drawn, it reports the problem
     and makes NO changes.

THE {CODES}
-----------
  {8}   = new line   (line break inside the same text box)
  {7}   = new page   (clears the box; usually written as {6}{7})
  {6}   = clear / pre-page code (leave it next to {7})
  {2}{3}{5} = the game inserts a name or value here (a character name, a number).
              Leave these where they are; deleting one desyncs the text.
  {1:xx}{4:xx}{9:xx} = codes that carry a value (xx = hex). Leave as-is.
  {{  }} = a literal '{' or '}' character (rare).

RULES
-----
* Do NOT add or remove whole [n] lines within a section - the game addresses
  messages by number, so the count per section must stay the same.
* Keep a backup of your .bin before applying.
* After applying, cold-boot the game (no save-state).
* A single text box shows about 20 characters wide and 4 lines tall; use {8}
  and {6}{7} to keep lines from running off the edge.
"""

import sys, struct, re, math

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
INV = {v:k for k,v in CHARMAP.items()}
ARG1 = {0x01,0x04,0x09}                 # control codes that carry one arg byte
SECNAME = {5:"dialogue",6:"misc",7:"summary",8:"endings"}

BLOCK_MAX = 0x8000                       # each scenario block must fit in 32 KB

# ---------------------------------------------------------------- EDC/ECC
_edc_lut=[]
for _i in range(256):
    _e=_i
    for _ in range(8): _e=(_e>>1)^(0xD8018001 if _e&1 else 0)
    _edc_lut.append(_e)
def _edc(d):
    e=0
    for b in d: e=(e>>8)^_edc_lut[(e^b)&0xFF]
    return e
_f=[0]*256; _b=[0]*256
for _i in range(256):
    _j=((_i<<1)^(0x11D if _i&0x80 else 0))&0xFF; _f[_i]=_j; _b[_i^_j]=_i
def _wpq(addr,data,mc,mn,mm,mi,out,oo):
    size=mc*mn
    for major in range(mc):
        idx=(major>>1)*mm+(major&1); a=0; bb=0
        for _ in range(mn):
            t=addr[idx] if idx<4 else data[idx-4]
            idx+=mi
            if idx>=size: idx-=size
            a^=t; bb^=t; a=_f[a]
        a=_b[_f[a]^bb]; out[oo+major]=a; out[oo+major+mc]=a^bb
def fix_form1(sec):
    sec[2072:2076]=struct.pack('<I',_edc(sec[16:2072]))
    ecc=bytearray(276); data=sec[16:16+2060]; addr=bytes(4)
    _wpq(addr,data,86,24,2,86,ecc,0)
    _wpq(addr,bytes(sec[16:16+2060])+bytes(ecc[:172]),52,43,86,88,ecc,172)
    sec[2076:2352]=ecc

# ---------------------------------------------------------------- ISO helpers
SECSIZE=2352; DATA_OFF=24
def _rs(f,lba):
    f.seek(lba*SECSIZE+DATA_OFF); return f.read(2048)
def _find_file(f, name):
    """Return (lba, size) for a file, searching root then LANG1 subdir."""
    pvd=_rs(f,16)
    root_lba=struct.unpack_from('<I',pvd,156+2)[0]
    root_len=struct.unpack_from('<I',pvd,156+10)[0]
    def parse_dir(lba,length):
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
    root=parse_dir(root_lba,root_len)
    for nm,lba,size,fl in root:
        if nm==name: return lba,size
    for nm,lba,size,fl in root:
        if fl&2 and nm not in ('','\x00','\x01'):
            for nm2,lba2,size2,fl2 in parse_dir(lba,size):
                if nm2==name: return lba2,size2
    raise SystemExit("Could not find %s on the disc"%name)

def read_scen(bin_path):
    with open(bin_path,'rb') as f:
        lba,size=_find_file(f,'SCEN.DAT')
        nsec=(size+2047)//2048
        data=bytearray()
        for i in range(nsec): data+=_rs(f,lba+i)
    return bytes(data), lba, size

def write_scen(bin_path, scen, lba, slot_bytes):
    data=bytes(scen)+b'\x00'*(slot_bytes-len(scen))
    nsec=slot_bytes//2048
    with open(bin_path,'r+b') as f:
        for i in range(nsec):
            f.seek((lba+i)*SECSIZE)
            sec=bytearray(f.read(SECSIZE))
            sec[DATA_OFF:DATA_OFF+2048]=data[i*2048:(i+1)*2048]
            fix_form1(sec)
            f.seek((lba+i)*SECSIZE)
            f.write(sec)

# ---------------------------------------------------------------- SCEN parse
def read_table(scen, base):
    n0=struct.unpack_from('<I',scen,base)[0]//4
    return [struct.unpack_from('<I',scen,base+i*4)[0] for i in range(n0)]

def parse_scen(scen):
    """Return (nblocks, blocks) where each block = dict with sub-offsets, bank sections."""
    tops=[struct.unpack_from('<I',scen,i*4)[0] for i in range(22)]
    blocks=[]
    for n in range(21):
        t=tops[n]
        sub=read_table(scen,t)                 # block section table
        block_secs=[scen[t+sub[i]:t+sub[i+1]] for i in range(len(sub)-1)]
        s2=t+sub[2]
        subs2=read_table(scen,s2)              # bank section table
        bank_secs=[scen[s2+subs2[i]:s2+subs2[i+1]] for i in range(len(subs2)-1)]
        blocks.append(dict(t=t, block_secs=block_secs, bank_secs=bank_secs))
    return tops, blocks

def split_msgs(section):
    msgs=section.split(b'\x00')
    if msgs and msgs[-1]==b'': msgs.pop()
    return msgs

# ---------------------------------------------------------------- decode / encode
def decode(msg):
    out=[]; i=0
    while i<len(msg):
        b=msg[i]
        if b<0x0a:
            if b in ARG1 and i+1<len(msg): out.append('{%d:%02x}'%(b,msg[i+1])); i+=2
            else: out.append('{%d}'%b); i+=1
        elif b<0xf7:
            g=b-0x0a; ch=INV.get(g)
            if ch=='{': out.append('{{')
            elif ch=='}': out.append('}}')
            elif ch is not None: out.append(ch)
            else: out.append('{g:%d}'%g)
            i+=1
        else:
            b2=msg[i+1] if i+1<len(msg) else 0; g=(b-0xf7)*255+b2+0xec
            out.append('{g:%d}'%g); i+=2
    return ''.join(out)

def encode(s):
    out=bytearray(); bad=[]; i=0; n=len(s)
    def put_glyph(g):
        if g<=0xec: out.append(g+0x0a)
        else:
            gg=g-0xec; out.append(0xf7+gg//255); out.append(gg%255)
    while i<n:
        c=s[i]
        if c=='{':
            if i+1<n and s[i+1]=='{': put_glyph(CHARMAP['{']); i+=2; continue
            j=s.find('}',i)
            if j<0: bad.append('{ (unclosed)'); i+=1; continue
            body=s[i+1:j]; i=j+1
            if body.startswith('g:'):
                put_glyph(int(body[2:])); continue
            if ':' in body:
                code,arg=body.split(':',1)
                out.append(int(code)); out.append(int(arg,16)); continue
            out.append(int(body)); continue
        if c=='}':
            if i+1<n and s[i+1]=='}': put_glyph(CHARMAP['}']); i+=2; continue
            bad.append('} (stray)'); i+=1; continue
        g=CHARMAP.get(c)
        if g is None: bad.append(c); i+=1; continue
        put_glyph(g); i+=1
    return bytes(out), bad

# ---------------------------------------------------------------- export
def export(bin_path, out_path):
    scen,_,_=read_scen(bin_path)
    tops,blocks=parse_scen(scen)
    L=[]
    L.append("# LANGRISSER I - dialogue / script.  Edit the text after each [n].")
    L.append("# KEEP the [n] index and the {codes}.  {8}=new line  {7}=new page")
    L.append("# {2}{3}{5}=game-inserted name/number (leave in place).  {{ }}=literal braces.")
    L.append("# Do NOT add or remove [n] lines.  Then run:  apply <disc.bin> <this file>")
    L.append("")
    total=0
    for n in range(21):
        nbank=len(blocks[n]['bank_secs'])
        for si in range(5, nbank):
            msgs=split_msgs(blocks[n]['bank_secs'][si])
            if not msgs: continue
            label=SECNAME.get(si, "sec%d"%si)
            if n==20 and si==5: label="quiz-dialogue"
            if n==20 and si==6: label="quiz-misc"
            L.append("@@ S%02d SEC%d  (%s)  [%d messages]"%(n,si,label,len(msgs)))
            for k,m in enumerate(msgs):
                L.append("[%d] %s"%(k,decode(m)))
                total+=1
            L.append("")
    with open(out_path,'w',encoding='utf-8') as f: f.write("\n".join(L))
    print("Exported %d messages to %s"%(total,out_path))
    print("Edit it, then:  python lang1_dialogue.py apply \"%s\" \"%s\""%(bin_path,out_path))

# ---------------------------------------------------------------- parse edited
HDR_RE=re.compile(r'^@@\s*S(\d+)\s+SEC(\d+)')
MSG_RE=re.compile(r'^\[(\d+)\]\s?(.*)$')
def parse_file(path):
    data={}   # (scen,sec) -> {idx: text}
    cur=None
    with open(path,encoding='utf-8') as f:
        for ln,raw in enumerate(f,1):
            line=raw.rstrip('\n').rstrip('\r')
            s=line.strip()
            if not s: continue
            if s.startswith('@@'):
                m=HDR_RE.match(s)
                if not m: raise SystemExit("Line %d: bad section header: %r"%(ln,line))
                cur=(int(m.group(1)),int(m.group(2))); data.setdefault(cur,{}); continue
            if s.startswith('#'): continue
            m=MSG_RE.match(line)
            if not m:
                raise SystemExit("Line %d: expected '[n] text' or a header  ->  %r"%(ln,line))
            if cur is None: raise SystemExit("Line %d: message before any @@ header"%ln)
            data[cur][int(m.group(1))]=m.group(2)
    return data

# ---------------------------------------------------------------- apply
def apply(bin_path, in_path):
    scen,lba,slot=read_scen(bin_path)
    slot_bytes=((slot+2047)//2048)*2048
    tops,blocks=parse_scen(scen)
    edits=parse_file(in_path)
    errors=[]

    # re-encode every edited section, validate count + characters
    new_bank_secs={}   # (n,si) -> bytes
    for (n,si),msgmap in edits.items():
        if n>=len(blocks) or si>=len(blocks[n]['bank_secs']):
            errors.append("S%02d SEC%d: no such section on this disc"%(n,si)); continue
        orig=split_msgs(blocks[n]['bank_secs'][si])
        idxs=sorted(msgmap)
        if idxs!=list(range(len(orig))):
            errors.append("S%02d SEC%d: expected messages 0..%d, got %s (do not add/remove lines)"
                          %(n,si,len(orig)-1,idxs if len(idxs)<12 else '%d entries'%len(idxs)))
            continue
        blob=bytearray()
        for k in idxs:
            b,bad=encode(msgmap[k])
            if bad: errors.append("S%02d SEC%d [%d]: bad token(s) %s"%(n,si,k,sorted(set(bad))))
            blob+=b+b'\x00'
        new_bank_secs[(n,si)]=bytes(blob)

    if errors:
        print("NOTHING WAS CHANGED - fix these first:\n")
        for e in errors[:60]: print("  * "+e)
        if len(errors)>60: print("  ... and %d more"%(len(errors)-60))
        sys.exit(1)

    # rebuild each block
    def build_table(sections):
        tab=[(len(sections)+1)*4]
        for s in sections: tab.append(tab[-1]+len(s))
        return b''.join(struct.pack('<I',v) for v in tab)+b''.join(sections)

    new_blocks=[]; over=[]
    for n in range(21):
        bank_secs=list(blocks[n]['bank_secs'])
        for si in range(len(bank_secs)):
            if (n,si) in new_bank_secs: bank_secs[si]=new_bank_secs[(n,si)]
        bank=build_table(bank_secs)
        block_secs=list(blocks[n]['block_secs'])
        block_secs[2]=bank                      # section 2 is always the text bank
        block=build_table(block_secs)
        pad=(-len(block))%0x800
        block=block+b'\x00'*pad
        if len(block)>BLOCK_MAX:
            over.append((n,len(block)))
        new_blocks.append(block)

    if over:
        print("NOTHING WAS CHANGED - these scenarios got too big (limit %d bytes):"%BLOCK_MAX)
        for n,sz in over: print("  * S%02d is %d bytes - shorten some of its text."%(n,sz))
        sys.exit(1)

    offs=[0x800]
    for b in new_blocks: offs.append(offs[-1]+len(b))
    total=offs[-1]
    if total>slot_bytes:
        print("NOTHING WAS CHANGED - the whole script grew to %d bytes but only %d fit."%(total,slot_bytes))
        print("Shorten some text and try again.")
        sys.exit(1)

    hdr=b''.join(struct.pack('<I',v) for v in offs)
    hdr=hdr+b'\x00'*(0x800-len(hdr))
    new=hdr+b''.join(new_blocks)
    write_scen(bin_path, new, lba, slot_bytes)
    print("Applied. Script is %d of %d available bytes."%(total,slot_bytes))
    print("Cold-boot the game (no save-state) to see the changes.")

# ---------------------------------------------------------------- main
def main():
    if len(sys.argv)!=4 or sys.argv[1] not in ('export','apply'):
        print(__doc__); sys.exit(1)
    if sys.argv[1]=='export': export(sys.argv[2],sys.argv[3])
    else: apply(sys.argv[2],sys.argv[3])

if __name__=='__main__':
    main()
