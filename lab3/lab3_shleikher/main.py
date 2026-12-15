from modes import *
from secrets import token_bytes
from pathlib import Path
h=bytes.fromhex
a=bytes(range(16))
b=h('00112233445566778899aabbccddeeff')
c=h('69c4e0d86a7b0430d8cdb78070b4c55a')
assert encrypt_block(b,a)==c and decrypt_block(c,a)==b
k=h('2b7e151628aed2a6abf7158809cf4f3c')
x=h('6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51')
assert cfb(x,k,a)==h('3b3fd92eb72dad20333449f8e83cfb4ac8a64537a0b3a93fcde3cdad9f1ce58b')
print('AES-128 / CFB128 OK')
for bad in (b'',bytes(16),b'a'*15+b'\x02'):
    try: unpad(bad)
    except ValueError: continue
    raise AssertionError()
for m in [b'',b'Hello',b'0123456789abcdef',b'0123456789abcdef!', 'Шифрование данных'.encode(),b'ABCD'*16]:
    iv=token_bytes(16)
    e=ecb(m,k)
    f=cfb(m,k,iv)
    assert ecb(e,k,True)==cfb(f,k,iv,True)==m
    print(len(m),m.decode(),len(e),len(f),'OK')
    print('IV',iv.hex())
    for name,data in [('ECB',e),('CFB',f)]:
        print(name,data.hex(' ', -16))
for name,data in [('input',m),('ECB',e),('CFB',f)]:
    Path(name+'.bin').write_bytes(data)
Path('iv.bin').write_bytes(iv)
