"""Re-flow merged EN text to real window geometry, with pagination."""
import re, json, struct, sys
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from l1text import tokenize
CHARMAP=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/en_charmap.json'))

NORM={'’':"'", '‘':"'", '“':'"', '”':'"', '…':'...', '—':'-', '–':'-', '―':'-',
      '×':'x', '　':' ', '‥':'..', '・':'-', 'Ö':'O', 'ß':'ss', '。':'.', '、':',',
      'É':'E', 'Ü':'U', '！':'!', '？':'?', '「':'"', '」':'"', '〜':'~','～':'~'}
def normalize(s):
    return ''.join(NORM.get(c,c) for c in s)

BUDGET={'dialogue':(20,4),'misc':(20,1),'summary':(22,6),
        'quizd':(21,4),'quizm':(21,4),'endings':(20,4),
        'menu':(18,2),'names':(24,1),'items':(20,1)}

CTRL_W={2:6,3:2}
SOFT_NL={'dialogue','summary','quizd','quizm','endings'}  # reflow /8 as space

def split_atoms(s, dict_widths, soft_nl=False):
    s=normalize(s)
    toks=re.split(r'(/[1-9](?:\([0-9a-fA-F]{2}\))?)', s)
    seq=[]
    for t in toks:
        if t=='': continue
        if re.match(r'^/[1-9]', t):
            code=int(t[1]); arg=int(t[3:5],16) if len(t)>2 else None
            if code==6: continue
            if code==7: seq.append(('page',)); continue
            if code==8: seq.append(('sp',) if soft_nl else ('nl',)); continue
            b=bytes([code])+(bytes([arg]) if arg is not None else b'')
            if code==1: w=0
            elif code in CTRL_W: w=CTRL_W[code]
            elif code==4: w=dict_widths.get(arg,4)
            elif code==9: w=6
            elif code==5: w=1
            else: w=0
            seq.append(('ctrl',b,w))
        else:
            for ch in t:
                if ch==' ': seq.append(('sp',))
                else: seq.append(('ch',ch))
    return seq

def group_words(seq):
    out=[]; cur=[]; curw=0
    def flush():
        nonlocal cur,curw
        if cur: out.append(('word',cur,curw)); cur=[]; curw=0
    for a in seq:
        if a[0] in ('page','nl','sp'):
            flush(); out.append(a)
        elif a[0]=='ch':
            cur.append(a); curw+=1
        elif a[0]=='ctrl':
            cur.append(a); curw+=a[2]
    flush()
    return out

def reflow(s, section, dict_widths, budget=None):
    width,lpp=budget if budget else BUDGET.get(section,(20,4))
    words=group_words(split_atoms(s, dict_widths, section in SOFT_NL))
    pages=[[]]
    for w in words:
        if w[0]=='page': pages.append([])
        else: pages[-1].append(w)
    out_pages=[]
    for pg in pages:
        lines=[[]]; cur=0
        for w in pg:
            if w[0]=='nl':
                lines.append([]); cur=0
            elif w[0]=='sp':
                pass
            elif w[0]=='word':
                ww=w[2]
                if cur==0:
                    lines[-1].extend(w[1]); cur+=ww
                elif cur+1+ww<=width:
                    lines[-1].append(('sp',)); lines[-1].extend(w[1]); cur+=1+ww
                else:
                    lines.append(list(w[1])); cur=ww
        for ln in lines:
            while ln and ln[-1]==('sp',): ln.pop()
        lines=[ln for ln in lines if ln] or [[]]
        out_pages.append(lines)
    final=[]
    for lines in out_pages:
        for i in range(0,len(lines),lpp):
            final.append(lines[i:i+lpp])
    warns=[]
    out=bytearray()
    for pi,lines in enumerate(final):
        if pi>0: out+=b'\x06\x07'
        for li,ln in enumerate(lines):
            if li>0: out+=b'\x08'
            for a in ln:
                if a==('sp',): out.append(CHARMAP[' ']+0x0a)
                elif a[0]=='ctrl': out+=a[1]
                elif a[0]=='ch':
                    g=CHARMAP.get(a[1])
                    if g is None: warns.append(a[1]); g=CHARMAP['?']
                    out.append(g+0x0a)
    return bytes(out), warns
