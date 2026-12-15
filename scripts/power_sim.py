"""Simulated power for the holdout design.

    uv run --with numpy python scripts/power_sim.py pilot.json

Assumptions: random-arm detection rates drawn from the 11 dev bugs that
pass the checker; model-arm catch prob per bug = Beta task effect (conc 2) around a common mean."""
import json,sys
import numpy as np
P=np.array([r[4] for r in json.load(open(sys.argv[1])) if r[2]=="buggy" and r[3]])
rng=np.random.default_rng(0); SIMS=1000; B=2000
def sim(T,mode,gain,reps=3):
    sig=[];pt=[];wid=[];base=[]
    for _ in range(SIMS):
        surv=(np.arange(5)<3)[None].repeat(T,0) if mode=="quota" else rng.random((T,5))<11/35
        r=((1-rng.choice(P,(T,5)))**5)*surv            # exact expected random-arm false pass
        share=.6 if mode=="quota" else 11/35
        R=((1-P)**5).mean()*share; m=1-(R-gain)/share   # model catch prob giving that true gain
        if m>=1: return None
        q=rng.beta(2*m,2*(1-m),(T,1))
        h=(1-rng.binomial(reps,np.broadcast_to(q,(T,5)))/reps)*surv
        d=(r-h).mean(1); bs=d[rng.integers(0,T,(B,T))].mean(1); lo,hi=np.percentile(bs,[2.5,97.5])
        sig.append(lo>0);pt.append(d.mean()>=.10);wid.append(hi-lo);base.append(r.mean())
    return np.mean(base),np.mean(wid),np.mean(sig),np.mean(pt)
print("design    T  true_gain  random_FP  CIwidth  P(CI>0)  P(point>=10)")
for mode in("natural","quota"):
    for T in(20,40):
        for g in(0,.05,.10,.15,.20):
            o=sim(T,mode,g); print(f"{mode:8s} {T:3d}  {g:.2f}   ", "impossible" if o is None else "   ".join(f"{x:.2f}" for x in o))
