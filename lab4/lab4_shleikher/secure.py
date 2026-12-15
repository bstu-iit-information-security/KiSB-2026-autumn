from curve import O,select,add,double
from hmac import compare_digest

def joye(n,P):
    A,B=O,P
    for i in range(256):
        bit=(n>>i)&1
        U=select(B,A,bit)
        V=select(A,B,bit)
        W=add(double(U),V)
        A=select(A,W,bit)
        B=select(W,B,bit)
    return A

def equal(x,y):
    return compare_digest(x.to_bytes(32,'big'),y.to_bytes(32,'big'))
