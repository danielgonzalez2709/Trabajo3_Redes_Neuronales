"""NLL Poisson / BN de perdidas.py contra mpmath (60 digitos) y scipy; gradientes; salto en UMBRAL_STIRLING."""
import sys,math; sys.path.insert(0,__import__("os").path.abspath(__file__).split('/alucinaciones')[0])
import numpy as np, torch, mpmath as mp
from scipy.stats import nbinom, poisson
from src.m1_demanda import perdidas as pe
mp.mp.dps=60
def T(x,d=torch.float64,g=False): return torch.tensor([x],dtype=d,requires_grad=g)
def nb(y,m,k):
    y,m,k=map(mp.mpf,(y,m,k)); return -(mp.loggamma(y+k)-mp.loggamma(k)-mp.loggamma(y+1)+k*mp.log(k/(k+m))+y*mp.log(m/(k+m)))
def gm(y,m,k): y,m,k=map(mp.mpf,(y,m,k)); return k*(m-y)/(m*(k+m))
def gk(y,m,k): y,m,k=map(mp.mpf,(y,m,k)); return -(mp.digamma(y+k)-mp.digamma(k)+mp.log(k/(k+m))+1-(y+k)/(k+m))
def po(y,m): y,m=mp.mpf(y),mp.mpf(m); return m-y*mp.log(m)+mp.loggamma(y+1)
def rel(a,b): return float(abs(mp.mpf(a)-b)/abs(b)) if b!=0 else float(abs(a))
Y=[0,1,2,3,10,60,100,999,1000,2500,4000,7999,8000]; MU=[1e-3,.5,1.,50.,1000.,2500.,4000.,8000.]
K=[10.**e for e in range(-6,13)]+[3.7*10.**e for e in range(-6,12)]+[5e3,9e3,9999.,math.nextafter(1e4,0),1e4,math.nextafter(1e4,1e9),10001.,2e4]
for d in (torch.float32,torch.float64):
    wv=[];wa=[];wm=[];wk=[];ws=[]
    for y in Y:
        for m in MU:
            for k in K:
                M,Kt=T(m,d,True),T(k,d,True); m0,k0=M.item(),Kt.item()
                v=pe.nll_binomial_negativa(M,Kt,T(float(y),d)); v.backward(); e=nb(y,m0,k0)
                wv.append((rel(v.item(),e),y,m,k)); wa.append((float(abs(mp.mpf(v.item())-e)),y,m,k))
                wm.append((rel(M.grad.item(),gm(y,m0,k0)),y,m,k) if gm(y,m0,k0)!=0 else (abs(M.grad.item()),y,m,k))
                wk.append((rel(Kt.grad.item(),gk(y,m0,k0)),y,m,k,Kt.grad.item(),float(gk(y,m0,k0))))
                if d==torch.float64 and k<1e8: ws.append((rel(-nbinom.logpmf(y,k,k/(k+m)),e),y,m,k))
    print(d,'n',len(wv)); print('  NLL rel max',sorted(wv)[-4:]); print('  NLL abs max',max(wa)); print('  n rel>1e-11:',sum(w[0]>1e-11 for w in wv),' >1e-7:',sum(w[0]>1e-7 for w in wv))
    print('  d/dmu rel max',max(wm)); 
    for lim in (1e4,1e6,1e8,1e10,1e13): 
        print('  d/dk rel max k<=%g'%lim,max(w for w in wk if w[3]<=lim))
    if ws: print('  scipy rel max (k<1e8)',max(ws))
rng=np.random.default_rng(1)
print('-- barrido fino float64, 6000 puntos aleatorios realistas y cercanos al umbral')
w=[]
for i in range(6000):
    k=float(10**rng.uniform(-6,12)) if i%2 else float(rng.uniform(1e3,2e4)); m=float(10**rng.uniform(0,3.9)); y=int(rng.integers(0,8001)) if i%3 else int(max(0,rng.poisson(min(m,8000))))
    w.append((rel(pe.nll_binomial_negativa(T(m),T(k),T(float(y))).item(),nb(y,m,k)),y,m,k))
w.sort(); print('  rel max',w[-5:],'n>1e-11',sum(a[0]>1e-11 for a in w))
w=[]
for k in (5e3,8e3,9e3,9.9e3,9999.,9999.9):
    for y in range(0,50):
        for m in (.5,1.,2.,5.): w.append((rel(pe.nll_binomial_negativa(T(m),T(k),T(float(y))).item(),nb(y,m,k)),y,m,k))
print('  k bajo el umbral, y pequeno: rel max',max(w),'n>1e-11',sum(a[0]>1e-11 for a in w),'de',len(w))
print('-- umbral: 1e4 exacto y vecinos (valor, grad k, grad mu), exactos')
for y,m in((0,50.),(1,1.),(60,50.),(2500,2500.),(8000,5000.),(8000,8000.)):
    for k in(math.nextafter(1e4,0),1e4,math.nextafter(1e4,1e9)):
        M,Kt=T(m,g=True),T(k,g=True); v=pe.nll_binomial_negativa(M,Kt,T(float(y))); v.backward()
        print('  y%5d mu%6g k%.12f errval %.1e gk %.12e relgk %.1e relgm %.1e'%(y,m,k,float(mp.mpf(v.item())-nb(y,m,k)),Kt.grad.item(),rel(Kt.grad.item(),gk(y,m,k)),rel(M.grad.item(),gm(y,m,k))))
x=mp.mpf(10)**4; S=lambda x:mp.loggamma(x)-((x-.5)*mp.log(x)-x+mp.log(2*mp.pi)/2)
for x in (mp.mpf(10)**4,mp.mpf(18000)): print('-- Stirling resto real S-S2 =',mp.nstr(S(x)-(1/(12*x)-1/(360*x**3)),8),'; cota 1/(1260x^5) =',mp.nstr(1/(1260*x**5),8))
print('-- Poisson')
for d in(torch.float32,torch.float64):
    w=[];g=[]
    for y in Y:
        for m in MU:
            M=T(m,d,True); v=pe.nll_poisson(M,T(float(y),d),completa=True); v.backward(); w.append((rel(v.item(),po(y,M.item())),y,m)); ge=1-mp.mpf(y)/mp.mpf(M.item()); g.append(rel(M.grad.item(),ge))
    print('  ',d,'rel max',max(w),'grad',max(g))
print('  scipy',max(abs(float(po(y,m))+poisson.logpmf(y,m))/abs(float(po(y,m))) for y in Y for m in MU))
print('-- limite k->inf: NLL_BN(mu=50,y=60)-Poisson completa')
for k in(1e3,1e6,1e9,1e12): print('  k=%g'%k,pe.nll_binomial_negativa(T(50.),T(k),T(60.)).item()-pe.nll_poisson(T(50.),T(60.),completa=True).item(),'exacto',float(nb(60,50,k)-po(60,50)),'teorico -( (y-mu)^2-y )/(2k) =',-((10)**2-60)/(2*k))
print('-- resta directa')
for d in(torch.float32,torch.float64):
    for k in (1e4,1e6,1e7,1e9,1e12):
        m,y,kk=T(50.,d),T(60.,d),T(k,d)
        naive=-(torch.lgamma(y+kk)-torch.lgamma(kk)-torch.lgamma(y+1)+kk*torch.log(kk/(kk+m))+y*torch.log(m/(kk+m)))
        naive2=-(torch.lgamma(y+kk)-torch.lgamma(kk)-torch.lgamma(y+1)-kk*torch.log1p(m/kk)+y*torch.log(m/(kk+m)))
        naive3=-(torch.lgamma(y+kk)-torch.lgamma(kk)-y*torch.log(kk)-torch.lgamma(y+1)+y*torch.log(m)-(kk+y)*torch.log1p(m/kk))
        print('  ',d,'k=%g'%k,naive.item(),naive2.item(),naive3.item(),'exacto',float(nb(60,50,k)))
