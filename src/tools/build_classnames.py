import struct, re, json
base=0x80010000; H=2048
raw=bytearray(open('/tmp/files/LANG1/LANG1.EXE','rb').read())
def fo(v): return H+(v-base)
SLOTS=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/en_charmap.json'))
tbl16=lambda b: struct.unpack_from('<H',raw,fo(0x80077eb8)+b*2)[0]
def real_decode(b):
    if b==0x47: return 0x1d0
    if b==0x20: return 0x54
    if b==0x30: return 0x5e
    if 0x31<=b<=0x39: return b+0x24
    if b<0xb1:  return tbl16(b)
    if b<=0xd6: return b-0xb1
    return None
g2b={}
for b in range(0x100):
    g=real_decode(b)
    if g is not None and g not in g2b: g2b[g]=b
def enc(s):
    out=bytearray()
    for ch in s:
        g=SLOTS.get(ch)
        if g is None: raise SystemExit('cannot encode %r'%ch)
        if g<=0x25:            # glyph reachable as byte = g+0xb1 (both renderers use byte-0xb1)
            out.append(g+0xb1)
        elif g in g2b:
            out.append(g2b[g])
        else: raise SystemExit('cannot encode %r'%ch)
    return bytes(out)
R='/sessions/great-fervent-brahmagupta/mnt/outputs/repo/langrisser/L2oolFiles/Exe/Extracted'
en=re.findall(r'#EN:(.*)',open(R+'/L1ExeBlock1.txt',encoding='utf-8').read())
clean=lambda s:s.rstrip('.').strip()
ARRAY=0x8007a4cc                      # TRUE base used by the game
ptrs=[]; i=fo(ARRAY)
while True:
    p=struct.unpack_from('<I',raw,i)[0]
    if not (0x8007a000<=p<0x8007f000): break
    ptrs.append(p); i+=4
NP=len(ptrs)                          # 255
cls_en=[clean(en[k]) if k<len(en) else '' for k in range(NP)]   # class k -> en[k]
PLACEHOLDER='________'
PLACEHOLDER_ADDR=0x8007a328     # original blank string, outside our repack regions
uniq=[]; seen=set()
for e in cls_en:
    if e==PLACEHOLDER: continue
    if e not in seen: seen.add(e); uniq.append(e)
A_START,A_SIZE=0x8007a334,406
B_START,B_SIZE=0x8007e5d8,746
items=sorted(uniq,key=lambda e:-(len(enc(e))+1))
addrA=A_START; addrB=B_START; usedA=usedB=0; straddr={}
for e in items:
    blob=enc(e)+b'\x00'; ln=len(blob)
    if usedA+ln<=A_SIZE: straddr[e]=addrA; raw[fo(addrA):fo(addrA)+ln]=blob; addrA+=ln; usedA+=ln
    elif usedB+ln<=B_SIZE: straddr[e]=addrB; raw[fo(addrB):fo(addrB)+ln]=blob; addrB+=ln; usedB+=ln
    else: raise SystemExit('overflow: '+e)
for s,used,size in [(A_START,usedA,A_SIZE),(B_START,usedB,B_SIZE)]:
    for a in range(s+used,s+size): raw[fo(a)]=0
straddr[PLACEHOLDER]=PLACEHOLDER_ADDR
for k in range(NP):
    struct.pack_into('<I',raw,fo(ARRAY)+k*4, straddr[cls_en[k]])
struct.pack_into('<I',raw,0x6b2c,0x24420002)   # font advance patch
open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/LANG1_CLASS.EXE','wb').write(raw)
print('packed A',usedA,'/',A_SIZE,' B',usedB,'/',B_SIZE,' unique',len(uniq))
# verify: decode through the REAL decoder + font slots
inv={v:k for k,v in SLOTS.items()}
def dec(p):
    s='';i=fo(p)
    while raw[i]!=0:
        s+=inv.get(real_decode(raw[i]),'·'); i+=1
    return s
bad=0
for k in range(NP):
    p=struct.unpack_from('<I',raw,fo(ARRAY)+k*4)[0]
    if dec(p)!=cls_en[k]: bad+=1
print('classes decoding correctly:',NP-bad,'/',NP)
for k in (0,1,4,6,71,95,198): 
    p=struct.unpack_from('<I',raw,fo(ARRAY)+k*4)[0]
    print(f'  class {k}: {dec(p)!r}')
orig=open('/tmp/files/LANG1/LANG1.EXE','rb').read()
diffs=[i for i in range(len(orig)) if orig[i]!=raw[i]]
aA=range(fo(A_START),fo(A_START+A_SIZE)); aB=range(fo(B_START),fo(B_START+B_SIZE))
aP=range(fo(ARRAY),fo(ARRAY)+NP*4); aADV=range(0x6b2c,0x6b30)
stray=[d for d in diffs if d not in aA and d not in aB and d not in aP and d not in aADV]
print('stray diffs outside safe regions:',len(stray))
