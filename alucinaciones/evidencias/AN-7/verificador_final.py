exec(open("alucinaciones/evidencias/AN-7/verificador_recalculo.py").read().split("print(\"== 1.")[0])
import contextlib
src=open("alucinaciones/evidencias/AN-7/verificador_recalculo.py").read()
def g_(m,o,s=None):
    pass
T={m:{o:mets(x,x[o])[None] for o in O} for m,x in DF.items()}
for red in SEM: T[red]={o:np.stack([mets(x,x[o]) for x in SEM[red]]) for o in O}
def pt(m,o,s=None):
    t=T[m][o].sum(1); t=t.mean(0) if s is None else t[s]; return t[2],t[0]
co=lambda p,r:p[0]+r*p[1]
rz=lambda r:min(co(pt("red_gru",o),r) for o in O)/min(co(pt(REF,o),r) for o in O)
n=lambda r:sum(min(co(pt("red_gru",o,s),r) for o in O)<min(co(pt(REF,o),r) for o in O) for s in range(30))
print("r=.16",n(.16),"r=.163",n(.163))
print("mín de semillas en rejilla fina .12-.3:",min((n(r),round(r,4)) for r in np.linspace(.12,.3,181)))
v=[(rz(r),r) for r in np.linspace(.15,.25,1001)]; print("razón .15-.25 min/max",min(v),max(v)); w=[(rz(r),r) for r in np.geomspace(1e-3,10,4001)];print("global",min(w),max(w))
print("r cuyo costo medio más barato es P75+ vs punto, todo r>.0371:",all(min(co(pt("red_gru",o),r) for o in O[2:])<co(pt("red_gru","punto"),r) for r in np.geomspace(.0372,100,2000)))
print("22.49/.0952",22.49/.0952,"9.30/.04665",9.30/.04665, "sobr%",241.62/5187.9, "14956:",(pt("red_gru","punto")[1]-pt("red_gru","q0.9")[1])/40,(pt("red_gru","q0.9")[0]-pt("red_gru","punto")[0])/40)
for k,r in (("r*",.04665011),("0.1",.1),("1",1.)):
    of=min(O,key=lambda o:co(pt("red_gru",o),r));oref=min(O,key=lambda o:co(pt(REF,o),r))
    a=T["red_gru"][of]; b=T[REF][oref][0]; cs=a[:,:,2]+r*a[:,:,0]; cr=b[:,2]+r*b[:,0]
    print(k,"plan con costo medio <:",int((cs.mean(0)<cr).sum()),"| por semilla, planes ganados: media %.1f min %d max %d"%((cs<cr).sum(1).mean(),(cs<cr).sum(1).min(),(cs<cr).sum(1).max()))
for o in ("q0.9",): print("sem.0 cuerda P90 reg:",)
