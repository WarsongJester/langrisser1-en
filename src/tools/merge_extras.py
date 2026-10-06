import sys, os, re, json, difflib
import openpyxl
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from decode import *
R='/sessions/great-fervent-brahmagupta/mnt/outputs/repo/langrisser/L1text'
OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/merged'
os.makedirs(OUT,exist_ok=True)
wb=openpyxl.load_workbook('/sessions/great-fervent-brahmagupta/mnt/uploads/Other Langrisser Stuff.xlsx', read_only=True)
scen=load()

def sheet_msgs(name):
    ws=wb[name]
    rows=[r[0] for r in ws.iter_rows(values_only=True)]
    msgs=[];cur=[]
    for r in rows:
        if not isinstance(r,str) or r.strip()=='': continue
        cur.append(r.rstrip())
        if r.rstrip().endswith('<>'):
            msgs.append('\n'.join(cur)); cur=[]
    if cur: msgs.append('\n'.join(cur))
    return msgs

def to_codes(text):
    t=text.replace('<>','').replace('<clrs>','<clsr>')
    pages=[p.strip('\n') for p in t.split('<clsr>')]
    out=[]
    for p in pages:
        lines=[l for l in p.split('\n') if l.strip()!='']
        out.append('/8'.join(l.strip() for l in lines))
    return '/6/7'.join(out)

def norm(s):
    s=re.sub(r'<[^>]*>','',s); s=re.sub(r'/\d','',s)
    return re.sub(r'[^a-z0-9]','',s.lower())

def repo_en(path):
    txt=open(path,encoding='utf-8').read()
    return re.findall(r'^#EN:(.*)$',txt,flags=re.M)

def dp_align(E,T):
    nE,nT=len(E),len(T)
    sim={}
    for i in range(nE):
        for j in range(nT):
            if E[i] and T[j]:
                r=difflib.SequenceMatcher(None,E[i],T[j]).ratio()
                if r>0.3: sim[(i,j)]=r
    dp=[[0.0]*(nT+1) for _ in range(nE+1)]
    bk=[[None]*(nT+1) for _ in range(nE+1)]
    for i in range(1,nE+1):
        for j in range(1,nT+1):
            best=dp[i-1][j]; mv='E'
            if dp[i][j-1]>best: best=dp[i][j-1]; mv='T'
            s=sim.get((i-1,j-1))
            if s is not None and dp[i-1][j-1]+s>=best: best=dp[i-1][j-1]+s; mv='M'
            dp[i][j]=best; bk[i][j]=mv
    res=[None]*nE; i,j=nE,nT
    while i>0 and j>0:
        mv=bk[i][j]
        if mv=='M': res[i-1]=j-1;i-=1;j-=1
        elif mv=='E': i-=1
        else: j-=1
    anchors=[(-1,-1)]+[(i,res[i]) for i in range(nE) if res[i] is not None]+[(nE,nT)]
    for (e0,t0),(e1,t1) in zip(anchors,anchors[1:]):
        eg=list(range(e0+1,e1)); tg=list(range(t0+1,t1))
        if eg and len(eg)==len(tg):
            for a,b_ in zip(eg,tg): res[a]=b_
    return res

def write(path, jps, ens, srcs):
    with open(path,'w',encoding='utf-8') as f:
        for i,(j,e,s) in enumerate(zip(jps,ens,srcs)):
            f.write(f'#{i}\nJP: {j}\nEN: {e}\nSRC: {s}\n\n')

def merge(bin_msgs, tim_sheet, out, ref_en=None):
    tim=sheet_msgs(tim_sheet)
    jps=[dec_string(m) for m in bin_msgs]
    if ref_en and len(ref_en)==len(bin_msgs):
        E=[norm(e) for e in ref_en]
    else:
        E=['' for _ in bin_msgs]; ref_en=None
    T=[norm(t) for t in tim]
    if ref_en:
        res=dp_align(E,T)
    else:
        res=[None]*len(bin_msgs)
        if len(tim)<=len(bin_msgs):
            for k in range(len(tim)): res[k]=k
        else:
            for k in range(len(bin_msgs)): res[k]=k
    ens=[];srcs=[]
    for i in range(len(bin_msgs)):
        if res[i] is not None:
            ens.append(to_codes(tim[res[i]])); srcs.append('WJ')
        elif ref_en:
            ens.append(ref_en[i]); srcs.append('repo-draft')
        else:
            ens.append(''); srcs.append('MISSING')
    write(out,jps,ens,srcs)
    return sum(1 for s in srcs if s=='WJ'), len(bin_msgs)

b20=text_bank(scen,20)
print('quiz dial:', merge(b20[5],'Scenario Quiz',f'{OUT}/scen20_quiz_dialogue.txt', repo_en(f'{R}/20/L1Scen20_dialogue.txt')))
print('quiz misc:', merge(b20[6],'Quiz Battle Explanations',f'{OUT}/scen20_quiz_misc.txt', repo_en(f'{R}/20/L1Scen20_misc.txt')))
s8=text_bank(scen,17)[8]
print('endings:', merge(s8,'Endings',f'{OUT}/scen17_endings.txt'))
b0=text_bank(scen,0)
print('names:', merge(b0[1],'Names',f'{OUT}/global_names.txt', repo_en(f'{R}/L1Scen0_charclass.txt')))
tim_items=sheet_msgs('Items')
jps=[dec_string(m) for m in b0[2]]
ref_items=repo_en(f'{R}/L1Scen0_items.txt')
ens=[];srcs=[]
for i in range(len(b0[2])):
    if i<len(tim_items) and tim_items[i].replace('<>','').strip():
        ens.append(to_codes(tim_items[i])); srcs.append('WJ')
    elif i<len(ref_items) and ref_items[i].strip():
        ens.append(ref_items[i]); srcs.append('repo-draft')
    else: ens.append(''); srcs.append('MISSING' if jps[i] else '')
write(f'{OUT}/global_items.txt',jps,ens,srcs)
print('items positional:',sum(1 for s in srcs if s=='WJ'),len(jps))
ws=wb['Menu']
rows=[r[0] for r in ws.iter_rows(values_only=True)]
ens=[r[4:] for r in rows if isinstance(r,str) and r.startswith('#EN:')]
gl=b0[0]
jps=[dec_string(m) for m in gl]
if len(ens)==len(gl):
    write(f'{OUT}/global_menu.txt',jps,ens,['WJ']*len(gl))
    print('menu: exact', len(gl))
else:
    ref=repo_en(f'{R}/L1Scen0_globals.txt')
    res=dp_align([norm(e) for e in ref],[norm(e) for e in ens])
    out=[];srcs=[]
    for i in range(len(gl)):
        if res[i] is not None: out.append(ens[res[i]]);srcs.append('WJ')
        else: out.append(ref[i]);srcs.append('repo-draft')
    write(f'{OUT}/global_menu.txt',jps,out,srcs)
    print('menu merged:',sum(1 for s in srcs if s=="WJ"),len(gl))
tim=sheet_msgs('Scenario Prologues')
for n in range(20):
    b=text_bank(scen,n)
    if len(b)<8: continue
    summ=b[7]
    ref=repo_en(f'{R}/{n}/L1Scen{n}_summary.txt')
    jps=[dec_string(m) for m in summ]
    ens=[];srcs=[]
    for i in range(len(summ)):
        if i==0 and n<len(tim):
            ens.append(to_codes(tim[n])); srcs.append('WJ')
        elif i<len(ref):
            ens.append(ref[i]); srcs.append('repo-draft')
        else: ens.append(''); srcs.append('MISSING')
    write(f'{OUT}/scen{n:02d}_summary.txt',jps,ens,srcs)
print('summaries written 0-19')
