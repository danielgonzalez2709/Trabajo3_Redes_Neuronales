"""Derivaciones independientes (sympy), escritas ANTES de leer src/m1_demanda/perdidas.py."""
import sympy as sp
y,mu,k,lam,t,s,r=sp.symbols('y mu k lambda tau sigma r',positive=True); m,yy,q=sp.symbols('m Y q',real=True)
po=-sp.expand_log(sp.log(lam**y*sp.exp(-lam)),force=True)+sp.loggamma(y+1)
print('Poisson',sp.simplify(po),'| d/dlam',sp.simplify(sp.diff(po,lam)),'| d2',sp.simplify(sp.diff(po,lam,2)))
# BN: mezcla Gamma(k, tasa k/mu) de Poisson
i=sp.gamma(y+k)/(1+k/mu)**(y+k) # int l^(y+k-1) e^{-l(1+k/mu)}
pm=(k/mu)**k/sp.gamma(k)*i/sp.gamma(y+1)
pmf=sp.gamma(y+k)/sp.gamma(k)/sp.gamma(y+1)*(k/(k+mu))**k*(mu/(k+mu))**y
print('mezcla Gamma-Poisson / pmf =',sp.simplify(sp.powsimp(sp.expand_log(sp.log(pm)-sp.log(pmf),force=True))),'(0 => igual)')
z=sp.symbols('z'); p=k/(k+mu); g=(p/(1-(1-p)*z))**k  # fgp
E=sp.simplify(sp.diff(g,z).subs(z,1)); V=sp.simplify(sp.diff(g,z,2).subs(z,1)+E-E**2)
print('media',E,'var',sp.simplify(V),'p=k/(k+mu) => scipy nbinom(n=k,p=k/(k+mu))')
nll=-(sp.loggamma(y+k)-sp.loggamma(k)-sp.loggamma(y+1)+k*sp.log(k/(k+mu))+y*sp.log(mu/(k+mu)))
print('NB d/dmu',sp.factor(sp.simplify(sp.diff(nll,mu))),'| d/dk',sp.simplify(sp.diff(nll,k)))
A=sp.integrate(sp.exp(-(1-t)*r/s),(r,0,sp.oo))+sp.integrate(sp.exp(-t*r/s),(r,0,sp.oo))
print('ALD normaliza: integral exp(-rho/s) =',sp.simplify(A),'=> const tau(1-tau)/sigma; -log f = rho/s + log s - log(tau(1-tau))')
pm_=sp.Function('F')
print('dE rho/dq = (1-tau)F(q) - tau(1-F(q)) = F(q)-tau => min en F(q)=tau; rho>=0; subgradiente en q=y: [-tau,1-tau]')
