from aes import encrypt_block,decrypt_block,xor

def pad(x):
    n=16-len(x)%16
    return x+bytes([n])*n

def unpad(x):
    if not x or len(x)%16: raise ValueError('size')
    n=x[-1]
    if not 1<=n<=16 or x[-n:]!=bytes([n])*n:
        raise ValueError('padding')
    return x[:-n]

def ecb(x,key,dec=False):
    f=decrypt_block if dec else encrypt_block
    if not dec: x=pad(x)
    y=b''.join(f(x[i:i+16],key) for i in range(0,len(x),16))
    return unpad(y) if dec else y

def cfb(x,key,iv,dec=False):
    if len(iv)!=16: raise ValueError('IV')
    out=bytearray()
    for i in range(0,len(x),16):
        block=x[i:i+16]
        y=xor(block,encrypt_block(iv,key))
        out.extend(y)
        iv=block if dec else y
    return bytes(out)
