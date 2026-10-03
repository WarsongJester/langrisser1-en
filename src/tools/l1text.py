"""Parse Langrisser I SCEN.DAT text banks."""
import struct

SCEN_PATH='/tmp/files/LANG1/SCEN.DAT'

def load():
    return open(SCEN_PATH,'rb').read()

def scen_block(scen, n):
    tops=[struct.unpack_from('<I',scen,i*4)[0] for i in range(22)]
    return tops[n], tops[n+1]

def read_table(scen, base):
    n0=struct.unpack_from('<I',scen,base)[0]//4
    return [struct.unpack_from('<I',scen,base+i*4)[0] for i in range(n0)]

def text_bank(scen, n):
    t,_=scen_block(scen,n)
    sub=read_table(scen,t)
    s2=t+sub[2]
    subs2=read_table(scen,s2)
    sects=[]
    for i in range(len(subs2)-1):
        seg=scen[s2+subs2[i]:s2+subs2[i+1]]
        msgs=seg.split(b'\0')
        if msgs and msgs[-1]==b'': msgs.pop()
        sects.append(msgs)
    return sects

ARG1={0x01,0x04,0x09}   # control codes consuming one arg byte

def tokenize(msg):
    out=[];i=0
    while i<len(msg):
        b=msg[i]
        if b<0x0a:
            if b in ARG1 and i+1<len(msg):
                out.append(('c',b,msg[i+1])); i+=2
            else:
                out.append(('c',b,None)); i+=1
        elif b<0xf7:
            out.append(('g',b-0x0a)); i+=1
        else:
            b2=msg[i+1] if i+1<len(msg) else 0
            out.append(('g',(b-0xf7)*255+b2+0xec)); i+=2
    return out

def parse_repo(path):
    import re
    txt=open(path,encoding='utf-8').read()
    jps=re.findall(r'^#JP:(.*)$',txt,flags=re.M)
    out=[]
    for jp in jps:
        items=[];i=0
        while i<len(jp):
            if jp[i]=='/' and i+1<len(jp) and jp[i+1] in '123456789':
                items.append('/'+jp[i+1]); i+=2
            else:
                items.append(jp[i]); i+=1
        out.append(items)
    return out
