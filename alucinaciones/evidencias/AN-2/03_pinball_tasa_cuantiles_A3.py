import sys,os; R=os.path.abspath(__file__).split('/alucinaciones')[0]; sys.path.insert(0,R); os.chdir(R)
import numpy as np, torch, math, pandas as pd
from scipy.stats import gamma
from scipy.integrate import quad
from src.m1_demanda import perdidas as pe, evaluacion as ev
try:
    from sklearn.metrics import mean_pinball_loss as mpl
except ImportError: mpl=None
rng=np.random.default_rng(7); D=torch.float64
print('== ALD: integral y P(Y<=m)'); 
for q in(.5,.75,.9,.95):
    s,m=1.7,3.; f=lambda y:q*(1-q)/s*math.exp(-pe._pinball_por_dia(torch.tensor(m,dtype=D),torch.tensor(y,dtype=D),q).item()/s)
    a,b=quad(f,m-600,m,limit=500)[0],quad(f,m,m+600,limit=500)[0]
    ys=torch.tensor(rng.gamma(4,600,20001)); g=torch.linspace(500,8000,15001,dtype=D); l=torch.stack([pe._pinball_por_dia(v,ys,q).mean() for v in g[::1]]); arg=g[l.argmin()].item()
    qh=torch.tensor([arg],dtype=D,requires_grad=True); pe.pinball(qh.expand(20001),ys,q).backward(); 
    print(q,'P(Y<=m)=%.8f total=%.8f'%(a,a+b),'| argmin %.1f cuantil muestral %.1f teorico %.1f'%(arg,np.quantile(ys,q),gamma.ppf(q,4,scale=600)),'| grad en argmin %.2e, F(q)-q=%.2e'%(qh.grad.item(),(ys<arg).double().mean()-q))
print('== gradientes: corto/pasado/empate')
for dt in(torch.float32,D):
  for q in(.1,.5,.9,.95):
    out=[]
    for qh in(8.,12.,10.):
        x=torch.tensor([qh],dtype=dt,requires_grad=True); pe.pinball(x,torch.tensor([10.],dtype=dt),q).backward(); out.append(x.grad.item())
    print(dt,q,out,'esperado',[-q,1-q,(1-2*q)/2])
y=rng.poisson(2500,500).astype(float); h=y+rng.normal(0,300,500)
for q in(.5,.75,.9,.95):
    a=pe.pinball(torch.tensor(h),torch.tensor(y),q).item(); print('pinball',q,a,'numpy',a-ev.pinball(y,h,q),'sklearn',a-mpl(y,h,alpha=q) if mpl else None,'invertida',ev.pinball(y,h,1-q))
Q=torch.tensor(np.stack([h,h+10,h+50,h+99],-1)); cs=(.5,.75,.9,.95)
print('multiple - media manual',pe.pinball_multiple(Q,torch.tensor(y),cs).item()-np.mean([ev.pinball(y,Q[:,i].numpy(),c) for i,c in enumerate(cs)]))
print('== EPSILON_TASA'); 
for dt in(torch.float32,D):
    for e,z0 in((2500.,.54),(1000.,.54),(4000.,.54)):
        z=torch.tensor([z0],dtype=dt); a=pe.tasa_positiva(z,e); b=e*torch.nn.functional.softplus(z); print(dt,e,'dif',(a-b).item(),'rel',((a-b)/b).item())
y_=torch.tensor(3000.,dtype=D); l0=3000.; print('sesgo del optimo: lambda*=media exacta (eps solo desplaza z en',1e-6/2500,'escala); NLL extra 0')
print('softplus(-200) f32',torch.nn.functional.softplus(torch.tensor(-200.)).item(),'f32 umbral de cero:',[z for z in range(-120,-80) if torch.nn.functional.softplus(torch.tensor(float(z))).item()==0][-1:])
z=torch.linspace(-30,30,100001,dtype=D,requires_grad=True); g=torch.autograd.grad(pe.tasa_positiva(z,7.).sum(),z)[0]; print('|dλ/dz − escala·σ(z)| max',(g-7*torch.sigmoid(z)).abs().max().item(),'; |softplus torch − log1p(e^z)| max',(torch.nn.functional.softplus(z)-torch.log1p(z.exp())).abs().max().item())
for z0 in (-5.,-14.,-30.,-100.,-200.):
    z=torch.tensor([z0],requires_grad=True); pe.nll_poisson(pe.tasa_positiva(z,2500.),torch.tensor([3000.])).backward(); print('  dNLL/dz f32 z=',z0,z.grad.item())
print('== cuantiles_monotonos sin cruce, 4e6 vectores por caso')
for dt in(torch.float16,torch.bfloat16,torch.float32,D):
    n=0;mn=float('inf')
    for sc,si in((1,1),(4000,5),(4000,40),(1e6,120),(1e-3,200)):
        b=(torch.randn(1000000)*sc).to(dt); inc=(torch.randn(1000000,3)*si).to(dt); qv=pe.cuantiles_monotonos(b,inc); d=qv[:,1:]-qv[:,:-1]; n+=int((d<0).sum()); 
    print(dt,'cruces',n)
b=torch.randn(1000000)*4000; inc=torch.randn(1000000,3)*40; cs_=torch.cumsum(torch.cat([b[:,None],torch.nn.functional.softplus(inc)],1),1); print('cumsum CPU f32 cruces',int((cs_[:,1:]<cs_[:,:-1]).sum()))
b=torch.randn(1000,dtype=D,requires_grad=True); inc=torch.randn(1000,3,dtype=D,requires_grad=True); print('gradcheck cuantiles',torch.autograd.gradcheck(pe.cuantiles_monotonos,(b[:8],inc[:8])))
print('== A3: razon_residuos por Monte Carlo (usa _dispersion_ruta)')
P=ev.PERIODO_ESTACIONAL; r=lambda f,n=300:(lambda v:'%.3f ± %.3f'%(np.mean(v),np.std(v)/n**.5))([ev._dispersion_ruta(f(),'x')['razon_residuos'] for _ in range(n)])
T=900;t=np.arange(T)
print('Poisson iid mu=2500:',r(lambda:rng.poisson(2500,T).astype(float)))
dow=np.array([.6,.8,.9,1,1.1,1.4,1.2])[t%7]*2500; print('Poisson con media por dia de semana:',r(lambda:rng.poisson(dow).astype(float)))
tr=1500+2*t; print('Poisson con tendencia LINEAL 1500->3300:',r(lambda:rng.poisson(tr).astype(float)))
print('Poisson con cambio de nivel 1500->3500:',r(lambda:rng.poisson(np.where(t<450,1500,3500)).astype(float)))
ex=tr*(1+.5*np.sin(2*np.pi*t/365)); print('Poisson con tendencia no lineal (anual):',r(lambda:rng.poisson(ex).astype(float)))
fe=np.where(t%30==0,5000,2500); print('Poisson con festivos (1 de cada 30):',r(lambda:rng.poisson(fe).astype(float)))
k=5.; print('BN k=5 mu=100 independiente (teorico 1+mu/k=21):',r(lambda:rng.poisson(rng.gamma(k,100/k,T)).astype(float)))
def ar(phi):
    e=rng.normal(0,1,T+50);x=np.zeros(T+50)
    for i in range(1,T+50):x[i]=phi*x[i-1]+(1-phi**2)**.5*e[i]
    return x[50:]
def thin(): # INAR(1): marginal Poisson(100), autocorr rho=.9^lag
    a=.95;y=np.zeros(T);y[0]=rng.poisson(100)
    for i in range(1,T):y[i]=rng.binomial(int(y[i-1]),a)+rng.poisson(100*(1-a))
    return y
print('INAR(1) marginal Poisson, rho7=.95^7=%.3f (esperado 1-rho7=%.3f):'%(.95**7,1-.95**7),r(thin,100))
dis=ev.__dict__
