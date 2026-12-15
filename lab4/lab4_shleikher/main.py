from protocols import *
from hashlib import sha256
def show(label,P):
    print(label+'.x',format(P.x,'064x'))
    print(label+'.y',format(P.y,'064x'))

assert valid(G) and multiply(q,G).z==0
for t in (0,1,2,3,q-1,q,randbelow(q)):
    assert affine(joye(t,G))==affine(multiply(t,G))
print('Joye / Double-and-Add OK')
da,A=keypair()
db,B=keypair()
SA,SB=shared(da,B),shared(db,A)
assert SA==SB and valid(SA)
for label,P in zip(('QA','QB','SA','SB'),(A,B,SA,SB)): show(label,P)
print('ECDH OK')
d,Q=keypair()
show('Q',Q)
for m,h in [('616263','ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'),
            ('68656c6c6f','2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824')]:
    assert sha256(bytes.fromhex(m)).hexdigest()==h
    e=int(h,16)
    r,s=sign(d,e)
    print('M',m)
    print('H',h)
    for label,x in [('r',r),('s',s),('s_changed',s^1)]:
        print(label,format(x,'064x'))
    assert verify(Q,e,r,s) and not verify(Q,e,r,s^1)
    assert not verify(Q,e^1,r,s) and not verify(Q,e,0,s)
    print('ECDSA OK / changed s rejected')
