"""AN-2b: gradiente en k en todo el dominio y en la frontera; maximo del error f64; lote mixto; extremos."""
import sys,os; R=os.path.abspath(__file__).split('/alucinaciones')[0]; sys.path.insert(0,R)
import math, numpy as np, torch, mpmath as mp
from src.m1_demanda import perdidas as pe
mp.mp.dps=60; U=pe.UMBRAL_STIRLING
def nb(y,m,k):
    y,m,k=map(mp.mpf,(y,m,k)); return -(mp.loggamma(y+k)-mp.loggamma(k)-mp.loggamma(y+1)+k*mp.log(k/(k+m))+y*mp.log(m/(k+m)))
def gk(y,m,k): y,m,k=map(mp.mpf,(y,m,k)); return -(mp.digamma(y+k)-mp.digamma(k)+mp.log(k/(k+m))+1-(y+k)/(k+m))
Y=[0,1,2,10,60,1000,2500,7999,8000]; MU=[.3,1.,50.,1000.,2500.,8000.]
for d in(torch.float32,torch.float64):
    up=lambda x,s: torch.nextafter(torch.tensor(x,dtype=d),torch.tensor(s,dtype=d)).item()
    K=[10.**e for e in range(-6,13)]+[3.7*10.**e for e in range(-6,12)]+[9e3,up(U,0.),U,up(U,1e9),1.1e4]
    pts=[(y,m,torch.tensor(k,dtype=d).item()) for y in Y for m in MU for k in K]
    pts=[(y,torch.tensor(m,dtype=d).item(),k) for y,m,k in pts]
    yt=torch.tensor([p[0] for p in pts],dtype=d); mt=torch.tensor([p[1] for p in pts],dtype=d); kt=torch.tensor([p[2] for p in pts],dtype=d,requires_grad=True)
    (pe.nll_binomial_negativa(mt,kt,yt)*1.0).backward(); g=kt.grad.double().numpy()*len(pts)  # lote MIXTO: ramas mezcladas
    r=[];sg=0
    for (y,m,k),a in zip(pts,g):
        e=gk(y,m,k); r.append((float(abs(mp.mpf(float(a))-e)/abs(e)),float(abs(mp.mpf(float(a))-e))*k,y,m,k,float(a),float(e))); 
    print(d,'n',len(r)); 
    for lo,hi in((0,9e3),(9e3,1.2e4),(1.2e4,1e7),(1e7,1e10),(1e10,1e13)):
        s=[x for x in r if lo<=x[4]<hi]; print('  k en [%g,%g): rel max %.1e (y,mu,k)=%s; |err|*k max (grad en log k, nats) %.1e; signos mal %d'%(lo,hi,max(s)[0],max(s)[2:5],max(x[1] for x in s),sum(x[5]*x[6]<0 for x in s)))
    print('  frontera exacta:',max(x for x in r if x[4]==U)[:5])
print('valor f64: busqueda densa del peor error (k 8e3..1e4)')
rng=np.random.default_rng(3); k=rng.uniform(8e3,1e4-1e-6,400); w=[]
for kk in [*k,9438.,*np.linspace(9430,9446,60)]:
    for y,m in((1,1.),(1,.7),(1,1.5),(2,2.)):
        e=nb(y,m,float(kk)); v=pe.nll_binomial_negativa(*(torch.tensor([x],dtype=torch.float64) for x in(m,float(kk),float(y)))).item(); w.append((float(abs(mp.mpf(v)-e)/e),y,m,float(kk)))
print('  n',len(w),'peores',sorted(w)[-3:])
print('where: gradiente en lote mixto [1e-120, 1e4, 1e12]:')
kt=torch.tensor([1e-120,1e4,1e12],dtype=torch.float64,requires_grad=True); pe.nll_binomial_negativa(torch.full((3,),50.,dtype=torch.float64),kt,torch.full((3,),60.,dtype=torch.float64)).backward(); print('  ',kt.grad.tolist())
k=torch.tensor([1e4],dtype=torch.float64,requires_grad=True); f=lambda q: pe.nll_binomial_negativa(torch.tensor([50.],dtype=torch.float64),q,torch.tensor([60.],dtype=torch.float64))
print('compartida expand:'); k=torch.tensor(1e4,dtype=torch.float64,requires_grad=True); pe.nll_binomial_negativa(torch.full((3,),2500.,dtype=torch.float64),k.expand(3),torch.full((3,),2500.,dtype=torch.float64)).backward(); print('  ',k.grad.item(),float(gk(2500,2500,1e4)))
