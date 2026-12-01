import random, math
def factible(C, n, s):
    if max(C) > n or sum(C) > n*(7-s): return False
    libres=[0]*n; pos=0
    for d,c in enumerate(C):
        usados=set()
        for _ in range(n-c):
            assert pos%n not in usados; usados.add(pos%n); libres[pos%n]+=1; pos+=1
    return all(l>=s for l in libres)
random.seed(0); fallos=0
for _ in range(200000):
    s=random.randint(0,6); C=[random.randint(0,30) for _ in range(7)]
    N=math.ceil(max(max(C), sum(C)/(7-s)))
    if not factible(C,N,s): fallos+=1
    if N>0 and max(C)<=N-1 and sum(C)<=(N-1)*(7-s): fallos+=1
print("casos 200000, fallos", fallos)
