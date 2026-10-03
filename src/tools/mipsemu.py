"""Minimal MIPS R3000 user-mode emulator for running PSX EXE functions in isolation."""
class EmuError(Exception): pass

class Emu:
    RAM_BASE=0x80000000; RAM_SIZE=0x00200000
    def __init__(self, exe_path=None, load_addr=0x80010000):
        self.ram=bytearray(self.RAM_SIZE)
        if exe_path:
            exe=open(exe_path,'rb').read()
            self.load(load_addr, exe[2048:])
    def load(self,addr,data):
        off=(addr-self.RAM_BASE)&0x1fffff
        self.ram[off:off+len(data)]=data
    def rd(self,a,n):
        off=(a-self.RAM_BASE)&0x1fffff
        return int.from_bytes(self.ram[off:off+n],'little')
    def wr(self,a,v,n):
        off=(a-self.RAM_BASE)&0x1fffff
        self.ram[off:off+n]=(v&((1<<(8*n))-1)).to_bytes(n,'little')
    def dump(self,a,n):
        off=(a-self.RAM_BASE)&0x1fffff
        return bytes(self.ram[off:off+n])
    def call(self,func,args=(),sp=0x801ffe00,max_steps=20_000_000,gp=None):
        r=[0]*32; self.r=r; self.hi=self.lo=0
        END=0x00d0beef
        pc=func; npc=pc+4
        r[29]=sp; r[31]=END
        if gp is not None: r[28]=gp
        for i,a in enumerate(args[:4]): r[4+i]=a
        rdm=self.rd; wrm=self.wr
        steps=0
        S32=lambda v: v-0x100000000 if v&0x80000000 else v
        while pc!=END:
            steps+=1
            if steps>max_steps: raise EmuError('step limit')
            w=rdm(pc,4)
            newpc=npc; npc2=npc+4
            op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; rd_=(w>>11)&31
            sh=(w>>6)&31; fn=w&63; imm=w&0xffff
            simm=imm-0x10000 if imm&0x8000 else imm
            if op==0:
                if fn==0: r[rd_]=(r[rt]<<sh)&0xffffffff
                elif fn==2: r[rd_]=r[rt]>>sh
                elif fn==3: r[rd_]=(S32(r[rt])>>sh)&0xffffffff
                elif fn==4: r[rd_]=(r[rt]<<(r[rs]&31))&0xffffffff
                elif fn==6: r[rd_]=r[rt]>>(r[rs]&31)
                elif fn==7: r[rd_]=(S32(r[rt])>>(r[rs]&31))&0xffffffff
                elif fn==8: npc2=r[rs]
                elif fn==9: r[rd_]=pc+8; npc2=r[rs]
                elif fn==16: r[rd_]=self.hi
                elif fn==17: self.hi=r[rs]
                elif fn==18: r[rd_]=self.lo
                elif fn==19: self.lo=r[rs]
                elif fn==24:
                    p=S32(r[rs])*S32(r[rt]); self.lo=p&0xffffffff; self.hi=(p>>32)&0xffffffff
                elif fn==25:
                    p=r[rs]*r[rt]; self.lo=p&0xffffffff; self.hi=(p>>32)&0xffffffff
                elif fn==26:
                    a,b=S32(r[rs]),S32(r[rt])
                    if b:
                        q=abs(a)//abs(b)
                        if (a<0)!=(b<0): q=-q
                        self.lo=q&0xffffffff; self.hi=(a-q*b)&0xffffffff
                elif fn==27:
                    a,b=r[rs],r[rt]
                    if b: self.lo=(a//b)&0xffffffff; self.hi=(a%b)&0xffffffff
                elif fn in (32,33): r[rd_]=(r[rs]+r[rt])&0xffffffff
                elif fn in (34,35): r[rd_]=(r[rs]-r[rt])&0xffffffff
                elif fn==36: r[rd_]=r[rs]&r[rt]
                elif fn==37: r[rd_]=r[rs]|r[rt]
                elif fn==38: r[rd_]=r[rs]^r[rt]
                elif fn==39: r[rd_]=(~(r[rs]|r[rt]))&0xffffffff
                elif fn==42: r[rd_]=1 if S32(r[rs])<S32(r[rt]) else 0
                elif fn==43: r[rd_]=1 if r[rs]<r[rt] else 0
                else: raise EmuError(f'fn{fn}@{pc:x}')
            elif op==1:
                c = S32(r[rs])<0 if (rt&1)==0 else S32(r[rs])>=0
                if rt&16: r[31]=pc+8
                if c: npc2=pc+4+(simm<<2)
            elif op==2: npc2=(pc&0xf0000000)|((w&0x3ffffff)<<2)
            elif op==3: r[31]=pc+8; npc2=(pc&0xf0000000)|((w&0x3ffffff)<<2)
            elif op==4:
                if r[rs]==r[rt]: npc2=pc+4+(simm<<2)
            elif op==5:
                if r[rs]!=r[rt]: npc2=pc+4+(simm<<2)
            elif op==6:
                if S32(r[rs])<=0: npc2=pc+4+(simm<<2)
            elif op==7:
                if S32(r[rs])>0: npc2=pc+4+(simm<<2)
            elif op in (8,9): r[rt]=(r[rs]+simm)&0xffffffff
            elif op==10: r[rt]=1 if S32(r[rs])<simm else 0
            elif op==11: r[rt]=1 if r[rs]<(simm&0xffffffff) else 0
            elif op==12: r[rt]=r[rs]&imm
            elif op==13: r[rt]=r[rs]|imm
            elif op==14: r[rt]=r[rs]^imm
            elif op==15: r[rt]=imm<<16
            elif op==32:
                v=rdm((r[rs]+simm)&0xffffffff,1); r[rt]=(v-0x100 if v&0x80 else v)&0xffffffff
            elif op==33:
                v=rdm((r[rs]+simm)&0xffffffff,2); r[rt]=(v-0x10000 if v&0x8000 else v)&0xffffffff
            elif op==34:
                a=(r[rs]+simm)&0xffffffff; al=a&3
                word=rdm(a&~3,4); shift=8*(3-al)
                r[rt]=((word<<shift)&0xffffffff)|(r[rt]&((1<<shift)-1))
            elif op==35: r[rt]=rdm((r[rs]+simm)&0xffffffff,4)
            elif op==36: r[rt]=rdm((r[rs]+simm)&0xffffffff,1)
            elif op==37: r[rt]=rdm((r[rs]+simm)&0xffffffff,2)
            elif op==38:
                a=(r[rs]+simm)&0xffffffff; al=a&3
                word=rdm(a&~3,4); shift=8*al
                keep=(0xffffffff<<(32-shift))&0xffffffff if shift else 0
                r[rt]=(word>>shift)|(r[rt]&keep)
            elif op==40: wrm((r[rs]+simm)&0xffffffff,r[rt],1)
            elif op==41: wrm((r[rs]+simm)&0xffffffff,r[rt],2)
            elif op==42:
                a=(r[rs]+simm)&0xffffffff; al=a&3
                word=rdm(a&~3,4); shift=8*(3-al)
                keep=(~(0xffffffff>>shift))&0xffffffff if shift else 0
                wrm(a&~3,(word&keep)|(r[rt]>>shift),4)
            elif op==43: wrm((r[rs]+simm)&0xffffffff,r[rt],4)
            elif op==46:
                a=(r[rs]+simm)&0xffffffff; al=a&3
                word=rdm(a&~3,4); shift=8*al
                wrm(a&~3,((r[rt]<<shift)&0xffffffff)|(word&((1<<shift)-1)),4)
            else: raise EmuError(f'op{op}@{pc:x}')
            r[0]=0
            pc=newpc; npc=npc2
        self.steps=steps
        return r[2]
