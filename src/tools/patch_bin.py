import sys, struct, shutil
sys.path.insert(0,'/sessions/great-fervent-brahmagupta/mnt/outputs/tools')
from edcecc import fix_form1
SRC="/tmp/game/Langrisser I & II (Japan)/Langrisser I & II (Japan) (Track 1).bin"
BIN='/tmp/patched_track1.bin'
shutil.copyfile(SRC,BIN)
f=open(BIN,'r+b')
def wfs(lba,data,pad_to=None):
    if pad_to: data=data+b'\x00'*(pad_to-len(data))
    for i in range((len(data)+2047)//2048):
        f.seek((lba+i)*2352); raw=bytearray(f.read(2352))
        ch=data[i*2048:(i+1)*2048]; ch=ch+b'\x00'*(2048-len(ch))
        raw[24:24+2048]=ch; fix_form1(raw); f.seek((lba+i)*2352); f.write(raw)
    return (len(data)+2047)//2048
scen=open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/SCEN_EN.DAT','rb').read()
assert len(scen)<=530432
print('SCEN',wfs(2558,scen,530432))
print('FONT',wfs(758,open('/sessions/great-fervent-brahmagupta/mnt/outputs/work/FONT_EN.DAT','rb').read()))
# EXE: advance patch ONLY (no class-name changes)
sec=13; f.seek((83+sec)*2352); raw=bytearray(f.read(2352))
so=0x6b2c-sec*2048
old=struct.unpack_from('<I',raw,24+so)[0]; assert old==0x24420003,hex(old)
struct.pack_into('<I',raw,24+so,0x24420002)
fix_form1(raw); f.seek((83+sec)*2352); f.write(raw)
print('EXE advance patch only:',hex(old),'-> 0x24420002')
f.close(); print('done')
