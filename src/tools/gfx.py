"""IMG.DAT graphics pipeline: unpack / edit / repack (uses tools/lzcodec.py)."""
import struct, sys
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from lzcodec import compress, decompress

def load_container(path):
    d=open(path,'rb').read()
    n=struct.unpack_from('<I',d,0)[0]//4
    offs=[struct.unpack_from('<I',d,i*4)[0] for i in range(n)]
    return d, offs

def unpack_all(path):
    d,offs=load_container(path)
    out={}
    for i in range(len(offs)):
        try: out[i]=decompress(d,offs[i])
        except Exception: out[i]=None
    return d,offs,out

def img_dims(blob):
    wt,ht=struct.unpack_from('<2H',blob,4)
    return wt*8, ht*8

def to_grid(blob):
    W,H=img_dims(blob); px=blob[8:8+W*H//2]
    g=[[0]*W for _ in range(H)]; o=0
    for y in range(H):
        for x in range(0,W,2):
            b=px[o]; o+=1
            g[y][x]=b&0xF; g[y][x+1]=b>>4
    return g

def from_grid(blob,g):
    W=len(g[0]); H=len(g)
    out=bytearray(blob[:8])
    for y in range(H):
        for x in range(0,W,2):
            out.append((g[y][x]&0xF) | ((g[y][x+1]&0xF)<<4))
    return bytes(out)

def rebuild(path, edits, out_path, max_size=None):
    """edits: {index: new_blob}. Keeps original compressed bytes for untouched
    entries; recompresses only edited ones; rewrites the offset table."""
    d,offs=load_container(path)
    n=len(offs)
    ends=[offs[i+1] if i+1<n else len(d) for i in range(n)]
    payloads=[]
    for i in range(n):
        if i in edits: payloads.append(compress(edits[i]))
        else: payloads.append(d[offs[i]:ends[i]])
    table=n*4
    new_offs=[]; cur=table
    for p in payloads:
        new_offs.append(cur); cur+=len(p)
    buf=bytearray()
    for o in new_offs: buf+=struct.pack('<I',o)
    for p in payloads: buf+=p
    if max_size and len(buf)>max_size:
        raise SystemExit(f'rebuilt {len(buf)} > {max_size}')
    open(out_path,'wb').write(bytes(buf))
    return len(d), len(buf)
