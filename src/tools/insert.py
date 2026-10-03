"""Encode merged EN text and rebuild SCEN.DAT."""
import sys, os, re, json, struct
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from l1text import read_table
M='/sessions/great-fervent-brahmagupta/mnt/outputs/merged'
CHARMAP=json.load(open('/sessions/great-fervent-brahmagupta/mnt/outputs/tools/en_charmap.json'))

import importlib, reflow as _rf; importlib.reload(_rf)
import l1text
def _dict_widths():
    scen=open('/tmp/files/LANG1/SCEN.DAT','rb').read()
    t=struct.unpack_from('<I',scen,0)[0]
    sub=l1text.read_table(scen,t)
    s2=t+sub[2]; subs2=l1text.read_table(scen,s2)
    dic=scen[s2+subs2[4]:s2+subs2[5]].split(b'\x00')[:-1]
    from l1text import tokenize
    return {i+1: sum(1 for tt in tokenize(m) if tt[0]=='g') for i,m in enumerate(dic)}
DICTW=_dict_widths()
_allwarn=[]
_overflow=[]
# shorter phrasings for strings whose JP box is small (index -> EN)
MENU_OVERRIDES={
 1:"Save?",
 0:"Load data?",
 4:"Still buy it?",
 5:"Inventory is full.",
 6:"Discard an item",
 7:"Discard which item?",
 8:"Discarding /2.",
 9:"/2 discarded.",
 48:"Not enough MP",
 49:"Got /8/2!",
 50:"/2/8equipped/8/2.",
 59:"learned!",
 62:"Class Chnge",
 65:"Magic/Summon",
 66:"/2's gear",
 70:"has acted",
 73:"Placement is fixed.",
 74:"/8Change class?/8Are you sure?",
 79:"Not enough gold",
 82:"Cannot equip that.",
 83:"Nothing left to sell.",
 84:"Purchased /2.",
 86:"/2 can't equip this.",
 87:"Setup is not complete!",
 90:"/2 is not placed.",
 91:"An unplaced /2/8still has soldiers.",
 99:"Aniki",
 100:"can't use.",
 123:"No save data found.",
 124:"Error reading saves.",
 127:"Load failed",
 131:"Format done",
 132:"Format failed",
 133:"Format stopped",
 134:"Card not ready./8Format it?",
 135:"Save slot?",
 139:"Reading card",
 141:"/3 left",
 142:"Card data",
 143:"No memory card",
 8:"Discard /2.",
 79:"Not enough G",
 86:"Can't equip that.",
}
ITEM_OVERRIDES={
 6:"D. Slayer", 9:"Dumbbell", 19:"Odin Shield", 21:"Lg. Shield",
 24:"Aslt. Suit", 35:"No Equip", 10:"Masaya Sword",
 87:"AT-4 MV-2 R1-6", 90:"AT+10 DF+2 A+3D+1", 93:"AT+12 DF+1 A+3D+1",
}
# hand-fitted description lines (index -> exact string content)
DESC_SET={
 37:"A traveler's knife for", 38:"defense.",
 40:"A giant hammer with a", 41:"curved head.",
 43:"A long, heavy two-handed", 44:"sword.",
 46:"A staff focusing the", 47:"user's magic.",
 49:"A lance blazing with", 50:"dragon fire",
 52:"A great axe soaked in", 53:"blood; it is cursed.",
 55:"A magic blade wielded by", 56:"a dragon slayer.",
 58:"The holy blade forged by", 59:"King Zieghart.",
 61:"The legendary blade of", 62:"holy Lushiris.",
 64:"Used in body building.", 65:"For REAL men. Is it...?",
 67:"An old sword with Pegasus", 68:"marks. Doubles EXP.",
 70:"A crystal holding a magic", 71:"stone.",
 73:"A holy rod, the key to", 74:"free Langrisser.", 75:"Magic up",
 76:"A holy rod, the key to", 77:"free Langrisser.", 78:"Magic up",
 79:"A dark rod, the key to", 80:"free Alhazard.", 81:"Magic up",
 82:"A bow of the finest yew.",
 85:"A mechanical crossbow.",
 88:"A dark blade bearing the", 89:"power of Chaos.",
 91:"A dark blade bearing the", 92:"power of Chaos.",
 94:"A shield carved with old", 95:"gods. Summoner's item...?",
 97:"A wooden shield bound in", 98:"iron bars.",
 100:"A heavy shield reinforced", 101:"with iron.",
 103:"Armor woven from many", 104:"iron rings.",
 106:"Heavy plates that guard", 107:"the torso.",
 109:"Said to have fallen from", 110:"the sky. Man-made?",
 112:"Durable clothes of thick", 113:"fabric.",
 115:"Light but strong armor of", 116:"dragon scales.",
 118:"A mystic robe enhanced", 119:"by magic.",
 121:"A talisman filled with", 122:"Gaia's boon",
 124:"A shining cross blessed", 125:"by a saint.",
 127:"A necklace bearing a", 128:"magic gem.",
 130:"Winged boots to run as", 131:"fast as wind.",
 133:"A crown of mystic power.", 134:"A+3 D+2", 135:"Cmd Rng+2",
 136:"The chain that caught the", 137:"wolf Fenrir. Summon?",
 139:"An ancient stone with a", 140:'riddle: "At level 10, the', 141:'wearer..."',
}
def _shorten_stat(s):
    s=s.replace("(includes troops)","(troops)").replace("Magic Range","M.Rng")
    s=s.replace("Magic Damage","M.Dmg").replace("Range Up","Rng")
    s=s.replace("Command Range","Cmd Rng")
    while "  " in s: s=s.replace("  "," ")
    return s
import re as _re
def _is_stat(s):
    t=s.strip()
    return bool(t) and bool(_re.match(r"^[A-Za-z.+\-0-9*()/%,'\" ]+$",t)) and bool(_re.search(r"[+*]|\b(AT|DF|MV|MP|HP|EXP|MDF|A|D)[+\-]?\d",t))
from l1text import tokenize as _tok
def _jp_geom(msg):
    """(max line width in glyphs, max lines per page) of original JP string"""
    pages=[[0]]
    for t in _tok(msg):
        if t[0]=='g': pages[-1][-1]+=1
        elif t[0]=='c':
            c=t[1]
            if c==7: pages.append([0])
            elif c==8: pages[-1].append(0)
            elif c==5: pages[-1][-1]+=1
            elif c==2: pages[-1][-1]+=5
            elif c==3: pages[-1][-1]+=3
            elif c==4: pages[-1][-1]+=DICTW.get(t[2],4)
            elif c==9: pages[-1][-1]+=5
    w=max((x for pg in pages for x in pg), default=0)
    l=max((len(pg) for pg in pages), default=1)
    return w,l
def encode_ui(s, tag, jp_msg, idx):
    """menu/items/names/misc: budget from the JP string's own geometry
    (EN chars = JP glyphs * 1.5, since 8px vs 12px)"""
    if tag=='menu' and idx in MENU_OVERRIDES: s=MENU_OVERRIDES[idx]
    if tag=='items' and idx in ITEM_OVERRIDES: s=ITEM_OVERRIDES[idx]
    if tag=='items' and _is_stat(s): s=_shorten_stat(s)
    w,l=_jp_geom(jp_msg)
    width=max(10,int(w*1.5)+1)
    if tag=='names': width=max(width,18)
    b,warn=_rf.reflow(s,'menu',DICTW,budget=(width,max(l,1)))
    _allwarn.extend((tag,c) for c in warn)
    # overflow check: count lines/pages produced vs budget
    nl=1; npg=1; cur=1
    for byte in b:
        if byte==8: cur+=1; nl=max(nl,cur)
        elif byte==7: npg+=1; cur=1
    if npg>1 or nl>l:
        _overflow.append((tag,idx,w,l,s[:40]))
    return b
def encode(s, tag):
    sec={'menu':'menu','names':'names','items':'items','endings':'endings',
         'quizd':'quizd','quizm':'quizm'}.get(tag)
    if sec is None:
        if tag.endswith('d'): sec='dialogue'
        elif tag.endswith('m'): sec='misc'
        elif tag.endswith('s'): sec='summary'
        else: sec='dialogue'
    b,w=_rf.reflow(s, sec, DICTW)
    _allwarn.extend((tag,c) for c in w)
    return b

def read_merged(path):
    txt=open(path,encoding='utf-8').read()
    return re.findall(r'^EN: (.*)$',txt,flags=re.M)

def build_section(strings):
    out=bytearray()
    for s in strings: out+=s+b'\x00'
    return bytes(out)

def build_bank(sections):
    n=len(sections)
    table=[(n+1)*4]
    for s in sections: table.append(table[-1]+len(s))
    return b''.join(struct.pack('<I',v) for v in table)+b''.join(sections)

def main():
    scen=open('/tmp/files/LANG1/SCEN.DAT','rb').read()
    tops=[struct.unpack_from('<I',scen,i*4)[0] for i in range(22)]
    import l1text as _lt
    _b0=_lt.text_bank(scen if isinstance(scen,bytes) else open('/tmp/files/LANG1/SCEN.DAT','rb').read(),0)
    g_menu=[encode_ui(e,'menu',_b0[0][i],i) for i,e in enumerate(read_merged(f'{M}/global_menu.txt'))]
    NAME_FIXES={'Boser':'Böser'}    # keep names consistent with dialogue spelling
    _names=[NAME_FIXES.get(e.strip(),e) for e in read_merged(f'{M}/global_names.txt')]
    g_names=[encode_ui(e,'names',_b0[1][i],i) for i,e in enumerate(_names)]
    item_en=read_merged(f'{M}/global_items.txt')
    # redistribute prose description runs (idx>=36) across their line-slots
    widths=[max(10,int(_jp_geom(m)[0]*1.5)+1) for m in _b0[2]]
    en2=list(item_en)
    i=36
    while i<len(en2):
        if en2[i].strip() and not _is_stat(en2[i]) and '/8' not in en2[i]:
            j=i
            run=[]
            while j<len(en2) and en2[j].strip() and not _is_stat(en2[j]) and '/8' not in en2[j]:
                run.append(j); j+=1
            if len(run)>1:
                text=' '.join(en2[k].strip() for k in run)
                words=text.split()
                lines=[]
                for k in run:
                    lines.append('')
                wi=0
                for k_idx,k in enumerate(run):
                    cap=widths[k]
                    cur=''
                    while wi<len(words):
                        cand=(cur+' '+words[wi]).strip()
                        if len(cand)<=cap: cur=cand; wi+=1
                        else: break
                    lines[k_idx]=cur
                if wi<len(words):
                    print(f'  ITEM DESC overflow at items[{run[0]}]: leftover "{" ".join(words[wi:])}"')
                for k_idx,k in enumerate(run):
                    en2[k]=lines[k_idx]
            i=j
        else:
            i+=1
    for k,v in DESC_SET.items():
        if k<len(en2): en2[k]=v
    g_items=[encode_ui(e,'items',_b0[2][i],i) for i,e in enumerate(en2)]
    blocks=[]
    for n in range(21):
        t=tops[n]; tend=tops[n+1]
        sub=read_table(scen,t)
        nsec=len(sub)-1
        s2=t+sub[2]
        subs2=read_table(scen,s2)
        orig_sects=[scen[s2+subs2[i]:s2+subs2[i+1]] for i in range(len(subs2)-1)]
        sects=[]
        sects.append(build_section(g_menu))
        sects.append(build_section(g_names))
        sects.append(build_section(g_items))
        # soundtest + JP dictionary: unused by EN text -> single null
        sects.append(b'\x00')
        sects.append(b'\x00')
        if n==20:
            dial=[encode(e,'quizd') for e in read_merged(f'{M}/scen20_quiz_dialogue.txt')]
            misc=[encode(e,'quizm') for e in read_merged(f'{M}/scen20_quiz_misc.txt')]
            sects.append(build_section(dial))
            sects.append(build_section(misc))
        else:
            dial=[encode(e,f's{n}d') for e in read_merged(f'{M}/scen{n:02d}_dialogue.txt')]
            rp=f'/sessions/great-fervent-brahmagupta/mnt/outputs/repo/langrisser/L1text/{n}/L1Scen{n}_misc.txt'
            mens=re.findall(r'^#EN:(.*)$',open(rp,encoding='utf-8').read(),flags=re.M)
            misc=[encode(e,f's{n}m') for e in mens]
            summ=[encode(e,f's{n}s') for e in read_merged(f'{M}/scen{n:02d}_summary.txt')]
            sects.append(build_section(dial))
            sects.append(build_section(misc))
            sects.append(build_section(summ))
            if n==17:
                ends=[encode(e,'endings') for e in read_merged(f'{M}/scen17_endings.txt')]
                sects.append(build_section(ends))
        bank=build_bank(sects)
        bsecs=[]
        for i in range(nsec):
            if i==2: bsecs.append(bank)
            else: bsecs.append(scen[t+sub[i]:t+sub[i+1]])
        table=[(nsec+1)*4]
        for s in bsecs: table.append(table[-1]+len(s))
        block=b''.join(struct.pack('<I',v) for v in table)+b''.join(bsecs)
        pad=(-len(block))%0x800
        block+=b'\x00'*pad
        blocks.append(block)
        print(f'block {n}: {tend-t:#x} -> {len(block):#x}', 'OVERFLOW!' if len(block)>0x8000 else '')
    hdr_size=0x800
    offs=[hdr_size]
    for b in blocks: offs.append(offs[-1]+len(b))
    hdr=b''.join(struct.pack('<I',v) for v in offs)
    hdr+=b'\x00'*(hdr_size-len(hdr))
    new=hdr+b''.join(blocks)
    open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/SCEN_EN.DAT','wb').write(new)
    print('SCEN_EN.DAT:',hex(len(new)),'orig:',hex(len(scen)))
    if _overflow:
        print('UI strings exceeding their JP box (need shortening):')
        for t,i,w,l,s in _overflow: print(f'  {t}[{i}] box {w}x{l}: {s}')
    if _allwarn:
        import collections
        c=collections.Counter(w[1] for w in _allwarn)
        print('unmapped chars:',dict(c))

main()
