"""Prueba test_nb_tiende_a_poisson...: cota 1.01|y-(y-mu)^2|/(2k)+redondeo, y mutantes mal convergidos (en memoria; no edita src)."""
import sys,os; R=os.path.abspath(__file__).split('/alucinaciones')[0]; sys.path.insert(0,R)
import mpmath as mp, torch, pytest, importlib
from src.m1_demanda import perdidas as pe
from tests import test_perdidas_m1 as tp
mp.mp.dps=60
def dif(y,m,k):
    y,m,k=map(mp.mpf,(y,m,k)); return -(mp.loggamma(y+k)-mp.loggamma(k)+k*mp.log(k/(k+m))+y*mp.log(m/(k+m)))-(m-y*mp.log(m))
C=[(0,100.),(8000,5000.),(8000,8000.),(60,50.)]; KS=(1e3,1e5,1e7,1e9)
for y,m in C:
    e=[dif(y,m,k) for k in KS]; pr=mp.mpf(y-(y-m)**2)/2/10**9
    print((y,m),'exactas',[mp.nstr(x,6) for x in e],'|d| decrece',all(abs(a)>abs(b) for a,b in zip(e,e[1:])),'; exacta/primer orden en 1e9 =',mp.nstr(e[-1]/pr,10))
    for d in(torch.float32,torch.float64):
        M=torch.tensor([m],dtype=d);Yt=torch.tensor([y],dtype=d); lim=pe.nll_poisson(M,Yt,completa=True).item()
        ds=[abs(pe.nll_binomial_negativa(M,torch.tensor([k],dtype=d),Yt).item()-lim) for k in KS]; red=2*abs(lim)*torch.finfo(d).eps+1e-9
        print('   ',d,['%.3e'%x for x in ds],'senal %.2e redondeo permitido %.2e  margen usado %.3f'%(abs(pr),red,ds[-1]/float(1.01*abs(pr)+red)))
orig=pe.nll_binomial_negativa; G=pe._log_cociente_gamma; S=pe._resto_stirling
def con_k(f): return lambda m,k,y,mascara=None: orig(m,f(k),y,mascara)
def base(expr):
    def h(m,k,y,mascara=None):
        M,K,Y=m.double(),k.double(),y.double(); return expr(M,K,Y).mean().to(m.dtype)
    return h
ll=lambda M,K,Y: G(Y,K)-torch.lgamma(Y+1)+Y*torch.log(M)-(K+Y)*torch.log1p(M/K)
def f32(m,k,y,mascara=None):
    m,k,y=m.float(),k.float(),y.float(); return -(torch.lgamma(y+k)-torch.lgamma(k)-torch.lgamma(y+1)+k*(k.log()-(k+m).log())+y*(m.log()-(k+m).log())).mean()
mut={'original':orig,'k/2 (converge 2x mas lento)':con_k(lambda k:k/2),'k*0.95':con_k(lambda k:k*.95),'k*2 (converge mas rapido)':con_k(lambda k:k*2),'sqrt(k)':con_k(torch.sqrt),'k acotada a 1e6':con_k(lambda k:k.clamp(max=1e6)),'k acotada a 1e8':con_k(lambda k:k.clamp(max=1e8)),
'1/k (Var=mu+k mu^2)':con_k(lambda k:1/k),'p y 1-p intercambiados':base(lambda M,K,Y:-(torch.lgamma(Y+K)-torch.lgamma(K)-torch.lgamma(Y+1)+K*torch.log(M/(K+M))+Y*torch.log(K/(K+M)))),
'sin lgamma(y+1)':base(lambda M,K,Y:-(ll(M,K,Y)+torch.lgamma(Y+1))),'resta directa f32':f32,'resta directa f64':base(lambda M,K,Y:-(torch.lgamma(Y+K)-torch.lgamma(K)-Y*K.log()-torch.lgamma(Y+1)+Y*M.log()-(K+Y)*torch.log1p(M/K))),
'(K) en vez de (K+Y) en log1p':base(lambda M,K,Y:-(ll(M,K,Y)+Y*torch.log1p(M/K))),'Poisson pura (ignora k)':lambda m,k,y,mascara=None: pe.nll_poisson(m,y,mascara,completa=True),'sesgo constante +1e-4':lambda *a: orig(*a)+1e-4,'sesgo relativo 5e-7':lambda *a: orig(*a)*(1+5e-7)}
for n,f in mut.items():
    pe.nll_binomial_negativa=f; res=[]
    for y,m in C:
        for d in(torch.float32,torch.float64):
            try: tp.test_nb_tiende_a_poisson_completa_cuando_k_crece.__wrapped__(y,m,d) if hasattr(tp.test_nb_tiende_a_poisson_completa_cuando_k_crece,'__wrapped__') else tp.test_nb_tiende_a_poisson_completa_cuando_k_crece(y,m,d); res.append('.')
            except (AssertionError,ValueError): res.append('F')
    print('%-32s'%n,''.join(res),'DETECTADO' if 'F' in res else 'pasa')
pe.nll_binomial_negativa=orig
pe._resto_stirling=lambda x:0*x
r=[]
for y,m in C:
    for d in(torch.float32,torch.float64):
        try: tp.test_nb_tiende_a_poisson_completa_cuando_k_crece(y,m,d); r.append('.')
        except AssertionError: r.append('F')
print('%-32s'%'S(x)=0',''.join(r))
