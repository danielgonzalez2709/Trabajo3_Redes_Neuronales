"""Gradiente en k == UMBRAL_STIRLING, peor error float64, cifra -850,7 del docstring, NaN, limites de la rama."""
import sys,os; R=os.path.abspath(__file__).split('/alucinaciones')[0]; sys.path.insert(0,R)
import math, itertools, numpy as np, torch, mpmath as mp
from src.m1_demanda import perdidas as pe
mp.mp.dps=60; print('torch',torch.__version__,'mpmath',mp.__version__)
def T(x,d=torch.float64,g=False): return torch.tensor([x],dtype=d,requires_grad=g)
def nb(y,m,k):
    y,m,k=map(mp.mpf,(y,m,k)); return -(mp.loggamma(y+k)-mp.loggamma(k)-mp.loggamma(y+1)+k*mp.log(k/(k+m))+y*mp.log(m/(k+m)))
def gk(y,m,k): y,m,k=map(mp.mpf,(y,m,k)); return -(mp.digamma(y+k)-mp.digamma(k)+mp.log(k/(k+m))+1-(y+k)/(k+m))
print('== A. d/dk en k == 1e4'); 
x=T(1e4,g=True); x.clamp(min=1e4).backward(); print(' derivada de clamp(min) en el empate:',x.grad.item())
for d in (torch.float64,torch.float32):
  for y,m in ((1.,1.),(60.,50.),(2500.,2500.),(8000.,5000.)):
    k=T(1e4,d,True); pe.nll_binomial_negativa(T(m,d),k,T(y,d)).backward()
    h=1e-1; f=lambda kk: pe.nll_binomial_negativa(T(m),T(kk),T(y)).item()
    print(' ',d,y,m,'autograd',k.grad.item(),'exacto',float(gk(y,m,1e4)),'dif.finitas(h=0.1)',(f(1e4+h)-f(1e4-h))/(2*h))
def arreglo(modo):
    def G(y,k):
        c=(k>pe.UMBRAL_STIRLING) if modo=='>' else (k>=pe.UMBRAL_STIRLING)
        directo=torch.lgamma(k+y)-torch.lgamma(k)-y*torch.log(k)
        kg=k.clamp(min=pe.UMBRAL_STIRLING) if modo=='>' else torch.where(c,k,torch.full_like(k,pe.UMBRAL_STIRLING))
        st=(kg+y-.5)*torch.log1p(y/kg)-y+pe._resto_stirling(kg+y)-pe._resto_stirling(kg)
        return torch.where(c,st,directo)
    return G
orig=pe._log_cociente_gamma
for modo in('where','>'):
    pe._log_cociente_gamma=arreglo(modo); k=T(1e4,g=True); pe.nll_binomial_negativa(T(2500.),k,T(2500.)).backward(); print(' arreglo',modo,k.grad.item(),'exacto',float(gk(2500,2500,1e4)))
pe._log_cociente_gamma=orig
print(' efecto en optimizacion: k=1e4 como parametro compartido, 1 paso; signo y magnitud del gradiente con y~BN(2500,k=5)')
rng=np.random.default_rng(0); y=torch.tensor(rng.poisson(rng.gamma(5,500,200)).astype(float)); 
for k0 in (9999.9,1e4,10000.1):
    k=torch.tensor(k0,dtype=torch.float64,requires_grad=True); pe.nll_binomial_negativa(torch.full_like(y,2500.),k.expand(200),y).backward(); print('   k0',k0,'grad',k.grad.item())
y=torch.tensor(rng.poisson(2500,200).astype(float))
for k0 in (9999.9,1e4,10000.1):
    k=torch.tensor(k0,dtype=torch.float64,requires_grad=True); pe.nll_binomial_negativa(torch.full_like(y,2500.),k.expand(200),y).backward(); print('   Poisson: k0',k0,'grad',k.grad.item())
print('== B. peor error relativo float64 (k en 5e3..1e4, y pequeno) frente a "<= 1e-11"')
w=[]
for k in [*np.linspace(5e3,9999.99,160)]:
    for y in range(0,12):
        for m in (.3,.7,1.,1.5,3.,6.):
            e=nb(y,m,float(k)); v=pe.nll_binomial_negativa(T(m),T(float(k)),T(float(y))).item(); w.append((float(abs(mp.mpf(v)-e)/abs(e)),y,m,float(k),float(abs(mp.mpf(v)-e))))
w.sort(); print(' n',len(w),'n>1e-11',sum(a[0]>1e-11 for a in w),'peores',w[-5:])
w=[]
for k in [*np.geomspace(1e-6,1e12,120)]:
    for m in (1000.,1500.,2500.,4000.):
        for f in (.5,.9,1.,1.1,2.):
            y=float(round(m*f)); e=nb(y,m,float(k)); v=pe.nll_binomial_negativa(T(m),T(float(k)),T(y)).item(); w.append((float(abs(mp.mpf(v)-e)/abs(e)),y,m,float(k)))
print(' realista (mu 1000-4000): rel max',max(w))
print('== C. "mu=50,y=60,k=1e9: -850,7" en float32; variantes de la resta directa')
m,y,k=(T(v,torch.float32) for v in(50.,60.,1e9)); lg=torch.lgamma
gam={'lg(y+k)-lg(k)-lg(y+1)':lg(y+k)-lg(k)-lg(y+1),'lg(y+k)-lg(y+1)-lg(k)':lg(y+k)-lg(y+1)-lg(k)}
logp={'log(k/(k+m))':torch.log(k/(k+m)),'logk-log(k+m)':torch.log(k)-torch.log(k+m),'-log1p(m/k)':-torch.log1p(m/k)}
log1={'log(m/(k+m))':torch.log(m/(k+m)),'logm-log(k+m)':torch.log(m)-torch.log(k+m),'log(1-p)':torch.log(1-k/(k+m))}
for a,b,c in itertools.product(gam,logp,log1): print('  ',a,'|',b,'|',c,'->',round((-(gam[a]+k*logp[b]+y*log1[c])).item(),3))
dire=lg(k+y)-lg(k)-y*torch.log(k); print('   G directo f32 (codigo sin Stirling):',round((-(dire-lg(y+1)+y*torch.log(m)-(k+y)*torch.log1p(m/k))).item(),3), '; con x[n>=16] (ruta SIMD):',torch.lgamma(torch.full((32,),1e9+60.))[0].item()-torch.lgamma(torch.full((32,),1e9))[0].item(),' escalar:',(lg(y+k)-lg(k)).item())
import torch.nn.functional as F
def pos(*a): return None
from torch.distributions import NegativeBinomial
print('   torch.distributions f32 probs:',-NegativeBinomial(total_count=k,probs=m/(k+m),validate_args=False).log_prob(y).item(),' logits:',-NegativeBinomial(total_count=k,logits=torch.log(m)-torch.log(k),validate_args=False).log_prob(y).item())
print('== D. sin clamp hay NaN con k=1e-120; fuera de dominio k>1e154:')
k=T(1e-120,g=True); q=k.clone(); st=(q+60-.5)*torch.log1p(60/q)-60+pe._resto_stirling(q+60)-pe._resto_stirling(q); torch.where(q>=1e4,st,torch.lgamma(q+60)-torch.lgamma(q)-60*torch.log(q)).backward(); print('  sin clamp grad',k.grad.item())
for kk in(1e-120,1e100,1e160,1e307):
    k=T(kk,g=True); v=pe.nll_binomial_negativa(T(50.),k,T(60.)); v.backward(); print('  con codigo k=%g'%kk,v.item(),k.grad.item())
print('== E. "pierde todas las cifras" la resta para k>=1e4 (float64): cifras correctas de G')
for kk in(1e4,1e6,1e9,1e12,1e15,1e17):
    d=torch.lgamma(T(kk+60))-torch.lgamma(T(kk))-60*torch.log(T(kk)); ex=mp.loggamma(mp.mpf(kk)+60)-mp.loggamma(mp.mpf(kk))-60*mp.log(mp.mpf(kk)); print('  k=%g rel'%kk,float(abs(mp.mpf(d.item())-ex)/abs(ex)))
