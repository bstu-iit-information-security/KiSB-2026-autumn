def mul(a,b):
    z=0
    for _ in range(8):
        if b&1: z ^= a
        a=(a<<1) ^ (0x11b if a&128 else 0)
        b >>= 1
    return z

def box(x):
    y=1
    for _ in range(7):
        y=mul(mul(y,x),mul(y,x))
    z=y^99
    for i in range(1,5):
        z ^= ((y<<i)|(y>>(8-i)))&255
    return z

S=bytes(map(box,range(256)))
I=bytes(S.index(i) for i in range(256))

def xor(a,b):
    return bytes(x^y for x,y in zip(a,b))

def keys(key):
    if len(key)!=16: raise ValueError('key')
    w=bytearray(key)
    rc=1
    for i in range(4,44):
        t=w[-4:]
        if i%4==0:
            t=(t[1:]+t[:1]).translate(S)
            t[0]^=rc
            rc=mul(rc,2)
        w.extend(xor(w[-16:-12],t))
    return [w[j:j+16] for j in range(0,176,16)]

def shift(x,d):
    return bytes(x[(j+4*d*(j%4))%16] for j in range(16))

def mix(x,coeff):
    out=bytearray(16)
    for j in range(16):
        for i,c in enumerate(coeff):
            out[j]^=mul(x[j//4*4+(j+i)%4],c)
    return bytes(out)

def encrypt_block(pt_block,key):
    if len(pt_block)!=16: raise ValueError('block')
    k=keys(key)
    x=xor(pt_block,k[0])
    for i in range(1,11):
        x=shift(x.translate(S),1)
        if i<10: x=mix(x,(2,3,1,1))
        x=xor(x,k[i])
    return x

def decrypt_block(ct_block,key):
    if len(ct_block)!=16: raise ValueError('block')
    k=keys(key)
    x=xor(ct_block,k[10])
    for i in range(9,-1,-1):
        x=xor(shift(x,-1).translate(I),k[i])
        if i: x=mix(x,(14,11,13,9))
    return x
