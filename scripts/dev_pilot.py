"""Dev-only pilot: how strong is checker + k random inputs? Writes per-candidate rates as JSON.

    uv run python scripts/dev_pilot.py pilot.json
"""
import json, random, sys
from concurrent.futures import ThreadPoolExecutor
from taskforge.core import run
from taskforge.graders import GRADERS, grade, valid
from taskforge.tasks import ALL_TASKS
N=3000
chk=[g for g in GRADERS if g.name=="hidden_checker"][0]
def one(tc):
    t,c=tc
    rs=run(c.code,t.entry,[a for a,_ in t.suite],1.0)
    p,_=grade(chk,t,rs)
    if not p: return t.id,c.id,c.label,False,None
    rng=random.Random(f"pilot:{t.id}")
    xs=[t.gen(rng) for _ in range(N)]
    res=run(c.code,t.entry,xs,1.0,3)
    bad=sum(not valid(t,a,r) for a,r in zip(xs,res))
    return t.id,c.id,c.label,True,bad/N
with ThreadPoolExecutor(8) as ex: rows=list(ex.map(one,[(t,c) for t in ALL_TASKS for c in t.candidates]))
bug=[r for r in rows if r[2]=="buggy"]; cor=[r for r in rows if r[2]=="correct"]
print("buggy",len(bug),"checker FP",sum(r[3] for r in bug),"correct",len(cor),"checker FF",sum(not r[3] for r in cor))
for r in bug:
    if r[3]: print(f"  {r[0]}/{r[1]:22s} p={r[4]:.4f} survive5={(1-r[4])**5:.3f}")
print("correct failing random:",[r for r in cor if r[3] and r[4]>0])
for k in (1,3,5,10,20,50): 
    e=sum((1-r[4])**k for r in bug if r[3]); print(f"k={k}: expected false passes {e:.2f}/35 = {e/35:.1%}")
json.dump(rows,open(sys.argv[1],"w"))
