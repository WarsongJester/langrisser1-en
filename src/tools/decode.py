import sys, json, os
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from l1text import *
gmap={int(k):v for k,v in json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/glyphmap.json')).items()}

def dec_string(msg, expand=None):
    out=[]
    for t in tokenize(msg):
        if t[0]=='g':
            out.append(gmap.get(t[1], '⟨%d⟩'%t[1]))
        else:
            code,arg=t[1],t[2]
            if code in (4,9) and expand:
                s=expand(code,arg)
                if s is not None: out.append(s); continue
            if arg is not None: out.append('/%d(%02x)'%(code,arg))
            else: out.append('/%d'%code)
    return ''.join(out)

scen=load()
bank=text_bank(scen,0)
names=[dec_string(m) for m in bank[1]]
dic=[dec_string(m) for m in bank[4]]
def expander(code,arg):
    if code==9:
        i=arg+1
        return names[i] if i<len(names) else None
    if code==4:
        i=arg-1
        return dic[i] if 0<=i<len(dic) else None
