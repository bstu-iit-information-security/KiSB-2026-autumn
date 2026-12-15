from curve import *
from secure import joye,equal
from secrets import randbelow

def keypair():
    d=1+randbelow(q-1)
    return d,affine(joye(d,G))

def shared(d,Q):
    if not valid(Q): raise ValueError('point')
    return affine(joye(d,Q))

def sign(d,e):
    while True:
        k=1+randbelow(q-1)
        r=affine(joye(k,G)).x%q
        s=pow(k,q-2,q)*(e+r*d)%q
        if r and s: return r,s

def verify(Q,e,r,s):
    if not valid(Q) or not (0<r<q and 0<s<q): return False
    w=pow(s,-1,q)
    C=add(multiply(e*w%q,G),multiply(r*w%q,Q))
    return bool(C.z) and equal(affine(C).x%q,r)
