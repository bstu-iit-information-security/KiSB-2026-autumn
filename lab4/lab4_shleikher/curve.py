from typing import NamedTuple
class Point(NamedTuple):
    x:int
    y:int
    z:int

p=int('FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F',16)
q=int('FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141',16)
a,b=int('00',16),int('07',16)
G=Point(int('79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798',16),
        int('483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8',16),1)
O=Point(1,1,0)

def select(A,B,bit):
    mask=-bit
    return Point(*(u^((u^v)&mask) for u,v in zip(A,B)))

def affine(P):
    x,y,z=P
    t=pow(z,p-2,p)
    return Point(x*t*t%p,y*t*t*t%p,int(z!=0))

def double(P):
    x,y,z=P
    m=3*x*x%p
    s=4*x*y*y%p
    X=(m*m-2*s)%p
    return Point(X,(m*(s-X)-8*y**4)%p,2*y*z%p)

def multiply(n,P):
    R=O
    for bit in bin(n)[2:]:
        R=double(R)
        if bit=='1': R=add(R,P)
    return R

def valid(P):
    x,y,z=P
    return z==1 and 0<=x<p and 0<=y<p and (y*y-x**3-a*x-b)%p==0

def homogeneous(P):
    x,y,z=P
    return Point(x*z%p,y,z**3%p)

def add(P,Q):
    # Полная формула для a=0 в однородных координатах.
    x,y,z=homogeneous(P)
    u,v,w=homogeneous(Q)
    D=3*x*u%p
    E=21*z*w%p
    F=21*(x*w+z*u)%p
    L=(x*v+y*u)%p
    M=(y*w+z*v)%p
    A=(y*v-E)%p
    B=(y*v+E)%p
    X=(L*A-M*F)%p
    Y=(A*B+D*F)%p
    Z=(M*B+D*L)%p
    return select(Point(X*Z%p,Y*Z*Z%p,Z),O,int(Z==0))
