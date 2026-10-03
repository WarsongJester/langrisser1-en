import sys, os, re, json, difflib
import openpyxl
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from decode import *
R='/sessions/great-fervent-brahmagupta/mnt/outputs/repo/langrisser/L1text'
OUT='/sessions/great-fervent-brahmagupta/mnt/outputs/merged'
os.makedirs(OUT,exist_ok=True)

wb=openpyxl.load_workbook('/sessions/great-fervent-brahmagupta/mnt/uploads/Langirsser I My Script.xlsx', read_only=True)
def sheet_messages(ws):
    rows=[]
    for row in ws.iter_rows(values_only=True):
        vals=[c for c in row if isinstance(c,str) and c.strip()!='']
        rows.append(vals[0] if vals else None)
    msgs=[]; cur=[]
    for r in rows:
        if r is None: continue
        if r.strip()=='Revised Script': continue
        cur.append(r)
        if r.rstrip().endswith('<>'):
            msgs.append(cur); cur=[]
    if cur: msgs.append(cur)
    import re as _re
    known=set()
    for lines in msgs:
        first=lines[0].strip()
        m=_re.match(r"^([^()<>]{1,26}?)\s*(\(.*\))\s*$", first)
        cand=m.group(1).strip() if m else first
        if len(cand)<=22 and '<' not in cand and not cand.endswith(('.','!','?','"',',')) and len(cand.split())<=3:
            known.add(cand)
    out=[]
    for lines in msgs:
        lines=[lines[0]]+[l for l in lines[1:]
               if not (l.strip() in known or
                       (_re.match(r"^([^()<>]{1,26}?)\s*\(.*\)\s*$", l.strip()) and
                        _re.match(r"^([^()<>]{1,26}?)\s*\(.*\)\s*$", l.strip()).group(1).strip() in known))]
        speaker=None; note=None
        body=lines
        first=lines[0].strip()
        m=_re.match(r"^([^()<>]{1,26}?)\s*(\(.*\))\s*$", first)
        if len(lines)>1 and m and not m.group(1).rstrip().endswith(('.','!','?','"',',')):
            speaker=m.group(1).strip(); note=m.group(2); body=lines[1:]
        elif (len(lines)>1 and len(first)<=22 and '<' not in first
            and not first.endswith(('.','!','?','"',','))
            and len(first.split())<=3):
            speaker=first; body=lines[1:]
        text='\n'.join(l.rstrip() for l in body)
        text=text.replace('<clrs>','<clsr>')
        out.append({'speaker':speaker,'text':text,'note':note})
    return out

def repo_pairs(path):
    txt=open(path,encoding='utf-8').read()
    jp=re.findall(r'^#JP:(.*)$',txt,flags=re.M)
    en=re.findall(r'^#EN:(.*)$',txt,flags=re.M)
    mt=re.findall(r'^#MT:(.*)$',txt,flags=re.M)
    return jp,en,mt

def norm(s):
    s=re.sub(r'<[^>]*>','',s)
    s=re.sub(r'/\d','',s)
    return re.sub(r'[^a-z0-9]','',s.lower())

NAMEMAP=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/namemap.json'))
SPEAKER_EQ={}
def align(tim_msgs, repo_en, repo_mt):
    T=[norm(m['text']) for m in tim_msgs]
    E=[norm(e) for e in repo_en]
    TS=[(m['speaker'] or '').strip().lower() for m in tim_msgs]
    ES=[NAMEMAP.get(mt.strip(),'').strip().lower() for mt in repo_mt]+['']*max(0,len(E)-len(repo_mt))
    nT,nE=len(T),len(E)
    sim={}
    for i in range(nE):
        for j in range(nT):
            r=difflib.SequenceMatcher(None,E[i],T[j]).ratio() if E[i] and T[j] else 0
            if ES[i] and TS[j]:
                eq = ES[i]==TS[j] or SPEAKER_EQ.get((ES[i],TS[j])) \
                     or difflib.SequenceMatcher(None,ES[i],TS[j]).ratio()>0.75
                if eq: r+=0.35
                else: r-=0.15
            if r>0.34: sim[(i,j)]=r
    dp=[[0.0]*(nT+1) for _ in range(nE+1)]
    bk=[[None]*(nT+1) for _ in range(nE+1)]
    for i in range(1,nE+1):
        for j in range(1,nT+1):
            best=dp[i-1][j]; move='skipE'
            if dp[i][j-1]>best: best=dp[i][j-1]; move='skipT'
            s=sim.get((i-1,j-1))
            if s and dp[i-1][j-1]+s>best: best=dp[i-1][j-1]+s; move='match'
            dp[i][j]=best; bk[i][j]=move
    res=[None]*nE
    i,j=nE,nT
    while i>0 and j>0:
        m=bk[i][j]
        if m=='match': res[i-1]=j-1; i-=1; j-=1
        elif m=='skipE': i-=1
        else: j-=1
    anchors=[(-1,-1)]+[(i,res[i]) for i in range(nE) if res[i] is not None]+[(nE,nT)]
    fill=[]
    for (e0,t0),(e1,t1) in zip(anchors,anchors[1:]):
        eg=list(range(e0+1,e1)); tg=list(range(t0+1,t1))
        if eg and len(eg)==len(tg):
            for a,b in zip(eg,tg): fill.append((a,b))
    for a,b in fill: res[a]=('pos',b)
    return res

def tim_to_codes(text):
    t=text.replace('<>','')
    parts=[p.strip('\n') for p in t.split('<clsr>')]
    pages=[]
    for p in parts:
        lines=[l for l in p.split('\n') if l.strip()!='']
        pages.append('/8'.join(l.strip() for l in lines))
    return '/6/7'.join(pages)

scen=load()
import collections
co=collections.Counter()
for n in range(20):
    tim=sheet_messages(wb[wb.sheetnames[n]])
    jp,en,mt=repo_pairs(f'{R}/{n}/L1Scen{n}_dialogue.txt')
    T=[norm(m['text']) for m in tim]
    E=[norm(e) for e in en]
    ES=[NAMEMAP.get(x.strip(),'').strip().lower() for x in mt]+['']*max(0,len(en)-len(mt))
    TS=[(m['speaker'] or '').strip().lower() for m in tim]
    for i in range(len(E)):
        for j in range(len(T)):
            if E[i] and T[j] and abs(i-j)<8:
                if difflib.SequenceMatcher(None,E[i],T[j]).ratio()>0.62 and ES[i] and TS[j]:
                    co[(ES[i],TS[j])]+=1
byE=collections.defaultdict(list)
for (e,t),c in co.items(): byE[e].append((c,t))
for e,lst in byE.items():
    lst.sort(reverse=True)
    if lst[0][0]>=3: SPEAKER_EQ[(e,lst[0][1])]=True
report=[]
for n in range(20):
    sheet=wb.sheetnames[n]
    tim=sheet_messages(wb[sheet])
    jp,en,mt=repo_pairs(f'{R}/{n}/L1Scen{n}_dialogue.txt')
    res=align(tim,en,mt)
    matched=sum(1 for x in res if x is not None)
    pos=sum(1 for x in res if isinstance(x,tuple))
    report.append((sheet,n,len(en),len(tim),matched,pos))
    with open(f'{OUT}/scen{n:02d}_dialogue.txt','w',encoding='utf-8') as f:
        f.write(f'# scenario {n} dialogue — binary msgs {len(en)}, tim msgs {len(tim)}, matched {matched}\n\n')
        for i in range(len(en)):
            f.write(f'#{i} MT:{mt[i] if i<len(mt) else ""}\n')
            f.write(f'JP: {jp[i]}\n')
            if res[i] is not None:
                ridx=res[i]; how='WJ'
                if isinstance(ridx,tuple): how='WJ-positional'; ridx=ridx[1]
                tm=tim[ridx]
                entxt=tim_to_codes(tm["text"])
                n2=jp[i].count('/2')
                note2=''
                if n2>0:
                    cnt=len(re.findall(r'\bLedin\b',entxt))
                    if cnt>=1:
                        entxt=re.sub(r'\bLedin\b','/2',entxt,count=min(n2,cnt))
                    else:
                        note2=' NOTE: JP uses /2 (player name) — place /2 manually'
                f.write(f'EN: {entxt}\n')
                f.write(f'SRC: {how} ({tm["speaker"] or "-"})'+(f' NOTE: {tm.get("note")}' if tm.get('note') else '')+note2+'\n')
            else:
                f.write(f'EN: {en[i]}\n')
                f.write(f'SRC: repo-draft\n')
            f.write('\n')
print('sheet scen binmsgs timmsgs matched (pos-filled)')
for r in report: print(*r)
