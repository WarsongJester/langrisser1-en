"""CD-ROM XA Mode2 Form1 EDC/ECC generation (ECM-style algorithm)."""
edc_lut=[]
for i in range(256):
    edc=i
    for _ in range(8):
        edc = (edc>>1) ^ (0xD8018001 if edc&1 else 0)
    edc_lut.append(edc)
def edc_compute(data):
    edc=0
    for b in data:
        edc = (edc>>8) ^ edc_lut[(edc^b)&0xFF]
    return edc
ecc_f_lut=[0]*256
ecc_b_lut=[0]*256
for i in range(256):
    j=(i<<1) ^ (0x11D if i&0x80 else 0)
    j&=0xFF
    ecc_f_lut[i]=j
    ecc_b_lut[i^j]=i
def ecc_writepq(address, data, major_count, minor_count, major_mult, minor_inc, out, out_off):
    size=major_count*minor_count
    for major in range(major_count):
        index=(major>>1)*major_mult + (major&1)
        ecc_a=0; ecc_b=0
        for minor in range(minor_count):
            if index<4: temp=address[index]
            else: temp=data[index-4]
            index+=minor_inc
            if index>=size: index-=size
            ecc_a^=temp
            ecc_b^=temp
            ecc_a=ecc_f_lut[ecc_a]
        ecc_a=ecc_b_lut[ecc_f_lut[ecc_a]^ecc_b]
        out[out_off+major]=ecc_a
        out[out_off+major+major_count]=ecc_a^ecc_b
def ecc_generate(sector, zero_address=True):
    address=bytes(4) if zero_address else bytes(sector[12:16])
    data=sector[16:16+2060]
    ecc=bytearray(276)
    ecc_writepq(address,data,86,24,2,86,ecc,0)
    dataq=bytes(sector[16:16+2060])+bytes(ecc[:172])
    ecc_writepq(address,dataq,52,43,86,88,ecc,172)
    sector[2076:2352]=ecc
def fix_form1(sector):
    import struct
    edc=edc_compute(sector[16:2072])
    sector[2072:2076]=struct.pack('<I',edc)
    ecc_generate(sector)
