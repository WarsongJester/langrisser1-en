import struct, json
base=0x80010000; H=2048
# base on the class-names EXE so class + char names are both translated
raw=bytearray(open('/tmp/backup/LANG1_CLASS.EXE','rb').read())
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
# half-width decode + half->full katakana
HW="｡｢｣､･ｦｧｨｩｪｫｬｭｮｯｰｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝﾞﾟ"
bm=dict(zip("ｦｧｨｩｪｫｬｭｮｯｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝｰ･",
            "ヲァィゥェォャュョッアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワンー・"))
DAKU={'カ':'ガ','キ':'ギ','ク':'グ','ケ':'ゲ','コ':'ゴ','サ':'ザ','シ':'ジ','ス':'ズ','セ':'ゼ','ソ':'ゾ','タ':'ダ','チ':'ヂ','ツ':'ヅ','テ':'デ','ト':'ド','ハ':'バ','ヒ':'ビ','フ':'ブ','ヘ':'ベ','ホ':'ボ','ウ':'ヴ'}
HAN={'ハ':'パ','ヒ':'ピ','フ':'プ','ヘ':'ペ','ホ':'ポ'}
def half2full(b):
    out=[]
    for by in b:
        ch=HW[by-0xA1] if 0xA1<=by<=0xDF else ' '
        if ch=='ﾞ' and out: out[-1]=DAKU.get(out[-1],out[-1])
        elif ch=='ﾟ' and out: out[-1]=HAN.get(out[-1],out[-1])
        else: out.append(bm.get(ch,ch))
    return ''.join(out)
EN=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/names_authoritative.json')); EN['']=''
TABLE=0x8007a940
POOL_START=0x8007e8c4; POOL_END=0x8007e9f5   # 305 bytes
off=fo(TABLE); ptrs=[]
while True:
    p=struct.unpack_from('<I',raw,off+len(ptrs)*4)[0]
    if not (0x8007e000<=p<0x8007f000): break
    ptrs.append(p)
# unique katakana strings in table order
uniq=list(dict.fromkeys(ptrs))
# build english blobs
en_for={}
for p in uniq:
    o=fo(p); e=raw.index(b'\x00',o); kf=half2full(raw[o:e])
    en_for[p]=(EN[kf] if kf in EN else (EN.get(kf.replace('・',' ')) if kf.replace('・',' ') in EN else '?'+kf))
# pack into pool
addr=POOL_START; newaddr={}
for p in uniq:
    blob=enc(en_for[p])+b'\x00'
    if addr+len(blob)>POOL_END: raise SystemExit('POOL OVERFLOW at %s'%en_for[p])
    newaddr[p]=addr; raw[fo(addr):fo(addr)+len(blob)]=blob; addr+=len(blob)
# zero the rest of the pool
for a in range(addr,POOL_END): raw[fo(a)]=0
# rewrite pointers (preserve sharing)
for i,p in enumerate(ptrs):
    struct.pack_into('<I',raw,fo(TABLE)+i*4,newaddr[p])
open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/LANG1_EN.EXE','wb').write(raw)
print('packed %d unique names into %d/%d bytes'%(len(uniq),addr-POOL_START,POOL_END-POOL_START))
# verify decode
inv={v:k for k,v in SLOTS.items()}
def dec(p):
    s='';i=fo(p)
    while raw[i]!=0: s+=inv.get(real_decode(raw[i]),'?'); i+=1
    return s
for i in (1,2,3,5,6,10,33,35):
    p=struct.unpack_from('<I',raw,fo(TABLE)+i*4)[0]
    print('  name[%d] -> %r'%(i,dec(p)))
# safety: diffs vs class EXE only in pool + table
cls=open('/tmp/backup/LANG1_CLASS.EXE','rb').read()
diffs=[i for i in range(len(cls)) if cls[i]!=raw[i]]
pool=range(fo(POOL_START),fo(POOL_END)); tab=range(fo(TABLE),fo(TABLE)+len(ptrs)*4)
stray=[x for x in diffs if x not in pool and x not in tab]
print('diffs vs class EXE:',len(diffs),' stray (outside pool/table):',len(stray))
