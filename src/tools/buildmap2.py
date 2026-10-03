import sys, collections, os, json, re
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from l1text import *
R='/sessions/great-fervent-brahmagupta/mnt/outputs/repo/langrisser/L1text'
scen=load()
bank0=text_bank(scen,0)
DICT=bank0[4]; NAMES=bank0[1]

def expand_tokens(msg):
    out=[]
    for t in tokenize(msg):
        if t[0]=='c' and t[1]==4:
            i=t[2]-1
            if 0<=i<len(DICT): out.extend(tokenize(DICT[i])); continue
        if t[0]=='c' and t[1]==9:
            i=t[2]+1
            if 0<=i<len(NAMES): out.extend(tokenize(NAMES[i])); continue
        out.append(t)
    return out

def align(tokens, items):
    out=[]; ri=0
    for t in tokens:
        if t[0]=='c':
            if t[1]==1: continue
            if ri<len(items) and items[ri]=='/%d'%t[1]: ri+=1; continue
            return None
        else:
            if ri>=len(items): return None
            it=items[ri]
            if it.startswith('/'): return None
            out.append((t[1],it)); ri+=1
    return out if ri==len(items) else None

pairs=[]
def add(bmsgs, path):
    if not os.path.exists(path): return
    rm=parse_repo(path)
    if len(bmsgs)!=len(rm): print('COUNT MISMATCH',path); return
    pairs.extend(zip(bmsgs,rm))
add(bank0[0],f'{R}/L1Scen0_globals.txt')
add(bank0[1],f'{R}/L1Scen0_charclass.txt')
add(bank0[2],f'{R}/L1Scen0_items.txt')
for n in range(21):
    b=text_bank(scen,n)
    for name,sect in [('dialogue',5),('misc',6),('summary',7)]:
        p=f'{R}/{n}/L1Scen{n}_{name}.txt'
        if os.path.exists(p) and sect<len(b): add(b[sect],p)
print('pairs:',len(pairs))
votes=collections.defaultdict(collections.Counter)
nal=0
for bm,rm in pairs:
    v=align(expand_tokens(bm),rm)
    if v is not None:
        nal+=1
        for g,ch in v: votes[g][ch]+=1
print('aligned:',nal,'/',len(pairs))
gmap={}
for g,c in votes.items():
    gmap[g]=c.most_common(1)[0][0]
# font-image-read additions (verified previously)
unk=[28, 68, 98, 179, 250, 297, 403, 431, 447, 480, 487, 495, 507, 508, 513, 523, 532, 666, 672, 684, 685, 693, 704, 726, 748, 787, 834, 835, 840, 844, 853, 854, 890, 894, 931, 974, 993, 1034, 1073, 1076, 1107, 1114, 1115, 1117, 1214, 1217, 1249, 1260, 1265, 1275, 1318, 1327, 1332, 1338, 1342, 1350, 1356, 1394, 1453, 1467]
chars='ヘペＬ極顔訪橋広百幕河都玉座興船功裏荒計画声幸姫企疲院財景婚位働春徳＆価巻境厳舷妻惨産斬弾談南爆繁評幼留林劣労益読商竹憶'
for g,c in zip(unk,chars): gmap.setdefault(g,c)
print('glyphs:',len(gmap))
json.dump({str(k):v for k,v in gmap.items()},open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/glyphmap.json','w'),ensure_ascii=False)
