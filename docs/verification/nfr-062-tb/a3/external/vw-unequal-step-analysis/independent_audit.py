# Independent audit: imports none of a3_impact.py, m1_a1_a2_dec.py, vw_unequal_steps.py. Integer ms / ns.
import json,re,sys,io,os,random,bisect,datetime as dt,contextlib,hashlib
from decimal import Decimal as D
from fractions import Fraction as Fr
n=sys.argv[1]; H=os.path.expanduser("~/"); E=H+"Desktop/devpulse/docs/requirements/evidence/nfr-062-ac14-restart/"; P=E+"sdk-1.29.0-private-internals/"
J=json.load(open(H+"Desktop/devpulse-a3-host-logs/vw-unequal-step-analysis/vw_unequal_steps.json"))
man={l.split("\t")[0]:l.split("\t")[2] for l in open(E+"MANIFEST.tsv") if l.count("\t")>=2}
used=[f"sdk-1.29.0-private-internals/{x}" for x in(f"raw_samples_{n}.json",f"trials_{n}.log",f"container_logs/{n}_collector.log")]+["public-api-sdk-1.46.1/ac14_eval.py","public-api-sdk-1.46.1/ac14_eval2.py"]
for u in used: assert hashlib.sha256(open(E+u,"rb").read()).hexdigest()==man[u],u
raw=json.loads(open(P+f"raw_samples_{n}.json").read(),parse_float=D); ms=lambda x:int(D(x)*1000)
def ser(h):
    d={}
    for s in raw["series"][h]:
        for t,v in s["values"]: d[ms(t)]=d.get(ms(t),0)+int(v)
    return sorted(d.items())
SR={h:ser(h) for h in("H1","H2","H3","H4")}; X=sorted({t for v in SR.values() for t,_ in v})
L=open(P+f"trials_{n}.log").read(); TR=[(ms(s),ms(t),int(o)) for o,s,t in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)",L)]
UP=int(re.search(r"UP=(\d+)",L)[1]); END=int(re.search(r"END=(\d+)",L)[1])*1000
F1=max(k for k,x in enumerate(X) if x<1797359731915+1); assert X[F1]<1797359731915<X[F1+1]
def codes(shift):                       # exact piecewise-constant step code as a function of the step edge e (ms)
    S={h:[(t+shift(t),v) for t,v in s] for h,s in SR.items()}; ts={h:[t for t,_ in s] for h,s in S.items()}
    cut=sorted({q for s in ts.values() for t in s for q in(t+1,t+20001,t-14999)})
    def ev(e):
        g=lambda h,a,b:[v for _,v in S[h][bisect.bisect_left(ts[h],a):bisect.bisect_left(ts[h],b)]]
        u=g("H1",e,e+15000)
        if not u or 0 in u: return 2
        for h,r in(("H2",3),("H3",4),("H4",5)):
            b,c=g(h,e-20000,e),g(h,e,e+15000)
            if not b or not c: return r
            inc,p=0,b[-1]
            for v in c: inc+=v-p if v>=p else v; p=v
            if (inc==0) if h=="H2" else inc>0: return r
        return 6
    cv=[ev(c) for c in cut]; return cut,cv
def at(C,e): return C[1][bisect.bisect_right(C[0],e)-1]
def res(C,i,th,b=0):                    # restart i (1-based), offset th, S moved by b
    S,T,_=TR[i-1]; S+=b; nx=TR[i][0] if i<12 else END; bad=[];rel=nev=rec=0;wit=False
    for ph in range(15):
        s=T+ph*1000;k=0;ok=False;cs=[]
        while s+15000<=min(nx,T+75000):
            c=at(C,s+th);cs.append(c)
            if c==6:
                if not ok: rec=max(rec,s+15000-T)
                ok=True
            elif ok: rel+=1
            else:k+=1
            s+=15000
        bad.append(k);nev+=not ok;wit|=len(cs)>1 and cs[0]!=6 and cs[1]!=6
    oh=sum(at(C,S+12000+(ph+15*k)*1000+th)==6 for ph in range(15) for k in range(20) if S+27000+(ph+15*k)*1000<=T)
    v=[("PASS" if max(bad)<=l and not nev and not rel and not oh else "FAIL") for l in(1,2)]
    return ((v[0],v[1],max(bad),sum(x<=1 for x in bad),oh,rel),rec if not nev else -1,wit)
sh=lambda a:(lambda t:a if t<=X[F1] else 0)
C0=codes(sh(0)); CA={a:codes(sh(a)) for a in range(-68,-45)}
# self-check: archived rule text, verbatim, decimals
src=open(E+"public-api-sdk-1.46.1/ac14_eval.py").read(); head=src[:src.index("worst_all, fails, rows")].replace("S = {h: raw(s) for h, s in SEL.items()}","S = _S")
e2=open(E+"public-api-sdk-1.46.1/ac14_eval2.py").read(); tail=e2[e2.index("exec(head, g)\n")+14:]
def frozen(i,th,a,b):
    S,T,o=TR[i-1]; nx=(TR[i][0] if i<12 else END); q=lambda m:D(m)/1000
    lg=f"UP={UP}\nTRIAL outage={o} stop={q(S+b)} restart_request={q(T)}\nEND=0\n"
    g={"__name__":"x","float":D,"open":lambda *x,**k:io.StringIO(lg),"_S":{h:[(q(t+sh(a)(t)-th),v) for t,v in s if S-200000<t<T+120000] for h,s in SR.items()}}
    av=sys.argv; sys.argv=["x","-","-"]; exec(head,g); sys.argv=av; g["end"]=q(nx); out=[]
    for lim in(1,2):
        f=io.StringIO()
        with contextlib.redirect_stdout(f): exec(tail,{"g":g,"limit":lim,"float":D})
        l=f.getvalue().splitlines()[0]; m=re.search(r"recovery\s+\S+?-\s*([\w.]+)s \| non-healthy steps \d+-(\d+) \| alignments within limit\s+(\d+)/15 \| outage steps \d+, healthy (\d+) \| relapses (\d+) \| no-recovery \d+ \| (\w+)",l); out.append(m.groups())
    return (out[0][5],out[1][5],int(out[0][1]),int(out[0][2]),int(out[0][3]),int(out[0][4])),(-1 if "nf" in out[0][0] else int(D(out[0][0])*1000))
rnd=random.Random("audit"+n); mis=0; cnt=0
for i in range(1,13):
    for th,b in((0,0),(rnd.randint(-300,140),rnd.randint(-1,1)),(rnd.randint(-60000,140),rnd.randint(-900,900))): cnt+=1; mis+=frozen(i,th,0,b)!=res(C0,i,th,b)[:2]
for _ in range(60):
    a=rnd.choice(list(CA)); th,b=rnd.choice([(rnd.randint(-290,170),rnd.randint(-1000,1000)),(rnd.randint(-290,170),rnd.randint(-30000,30000))]); cnt+=1; mis+=frozen(5,th,a,b)!=res(CA[a],5,th,b)[:2]
print(f"[{n}] frozen-text comparisons {cnt} mismatches {mis}")
# bounds
def ns(s): b,f=s.rstrip("Z").split("."); return int(dt.datetime.strptime(b+"+0000","%Y-%m-%dT%H:%M:%S%z").timestamp())*10**9+int(f.ljust(9,"0"))
EV={"sig":[],"done":[],"start":[]}
for l in open(P+f"container_logs/{n}_collector.log"):
    for k,t in(("sig","Received signal from OS"),("done","Shutdown complete."),("start","Starting otelcol...")):
        if t in l: w=l.split(); EV[k].append((ns(w[0]),ns(w[1])))
print("events",{k:len(v) for k,v in EV.items()}); m6=10**6
u=lambda p:min(p[0],p[1]+m6)
for k in range(12): S,T,_=TR[k]; assert S*m6-10**9<EV["sig"][k][0]<EV["done"][k][0]+1<T*m6+10**9 and T*m6-10**9<EV["start"][k+1][0]<T*m6+3*10**9
A1=[Fr(u(EV["sig"][k])-TR[k][0]*m6,m6) for k in range(12)]; A2=[Fr(u(EV["start"][k+1])-TR[k][1]*m6,m6) for k in range(12)]
A3=[Fr(EV["done"][k][1]-(TR[k][1]-TR[k][2]*1000)*m6,m6) for k in range(12)]; DN=[Fr(EV["done"][k][1]-TR[k][1]*m6,m6) for k in range(12)]
Lo=Fr(EV["start"][0][1]-(UP+1)*10**9,m6); f=float
bd={"L":Lo,"U":min(A1+A2),"pre_up":min(A1[:5]+A2[:4]),"post_up":min(A2[4:11]+A1[5:11]),"pre_lo_sleep":max(A3[:4]),"post_lo_sleep":max([A3[4]-68]+A3[5:11]),"post_lo_nondecreasing":max([DN[4]-68]+DN[5:11])}
print("bounds",{k:f(v) for k,v in bd.items()}, "argmin U",[("A1",k+1) for k in range(12) if A1[k]==bd["U"]]+[("A2",k+1) for k in range(12) if A2[k]==bd["U"]],"pre",[("A1",k+1) for k in range(12) if A1[k]==bd["pre_up"]]+[("A2",k+1) for k in range(12) if A2[k]==bd["pre_up"]],"post",[("A1",k+1) for k in range(12) if A1[k]==bd["post_up"]]+[("A2",k+1) for k in range(12) if A2[k]==bd["post_up"]],"post_lo",[k+1 for k in range(12) if DN[k]==bd["post_lo_nondecreasing"]])
o=J[n]; jb=o["bounds"]; print("bounds equal JSON:",all(abs(f(bd[a])-jb[b])<1e-9 for a,b in(("L","L_ms"),("pre_up","pre_upper"),("post_up","post_upper"),("pre_lo_sleep","pre_lower_sleep"),("post_lo_sleep","post_lower_sleep"))))
json.dump({k:[v.numerator,v.denominator] for k,v in bd.items()},open(f"b_{n}.json","w"))
print("F1 gap",X[F1],X[F1+1],"T4+75<F1",TR[3][1]+75000<X[F1],"S6-8>F1",TR[5][0]-8000>X[F1+1],"A3/A2 r5",f(A3[4]),f(A2[4]))
cl=lambda q:-((-q).__floor__()) if False else -(-q.numerator//q.denominator)
# baseline
base={i:{res(C0,i,t) for t in range(cl(Lo),cl(bd["U"])+1)} for i in range(1,13)}; js=lambda s:sorted([list(r[0]),r[1],r[2]] for r in s)
print("baseline VW equal JSON:",all(js(base[i])==o["reconstruction"]["restarts"][str(i)]["results"] for i in base)); 
M=json.load(open(H+"Desktop/devpulse/docs/verification/nfr-062-tb/a3/results/a3_impact.json"))["baseline"]; bad=[]
for i in base:
    b=M[f"{n}:{i}:VW"]; vs={r[0] for r in base[i]}
    if [sorted({v[j] for v in vs}) for j in(0,2,3,4,5)]!=[b[k] for k in("D60","worst","within","outage_healthy","relapse")]: bad.append(i)
print("baseline VW vs published a3_impact.json, differing restarts:",bad,"| VM-3 restart5 published",M[f"{n}:5:VM-3"])
# exhaustive restart 5: T part per (a, theta), outage part by exact interval intersection over b
S,T,_=TR[4]; lo,hi=o["restart5"]["theta_ms"]["all"]; vlo,vhi=o["restart5"]["theta_ms"]["VW band"]
def healthy_b(C,b,p,q):                  # any theta in [p,q] with an R6 outage step?
    for m in range(0,300):
        e=S+b+12000+m*1000
        if e+15000>T: break
        j=bisect.bisect_right(C[0],e+p)-1
        while j<len(C[0]) and C[0][j]<=e+q:
            if C[1][j]==6: return True
            j+=1
    return False
hot=[(a,b) for a in CA for b in range(-1000,1001) if healthy_b(CA[a],b,lo,hi)]
tset={r[0:2] for a in CA for t in range(lo,hi+1) for r in[res(CA[a],5,t)]}; tv={r[0:2] for a in CA for t in range(vlo,vhi+1) for r in[res(CA[a],5,t)]}
print("restart5 theta",lo,hi,"combinations",23*2001*(hi-lo+1),o["restart5"]["combinations"],"healthy outage combos",len(hot),"results all",tset,"VW",tv)
print("control: first verdict change neg/pos",next((-m for m in range(1,30001) if healthy_b(CA[-58],-m,vlo,vhi)),None),next((m for m in range(1,30001) if healthy_b(CA[-58],m,vlo,vhi)),None),o["first_host_change_that_changes_the_verdict_ms"])
# scenarios, ranges recomputed from own bounds
rng=lambda a,b:range(a,b+1); AS=rng(-68,-46); slp=(bd["post_lo_sleep"]-bd["pre_up"],bd["post_up"]-max(bd["L"],bd["pre_lo_sleep"]))
SC={"S0":[(0,0)],"S1":[(a,a) for a in AS],"S2":[(a,0) for a in AS],"S3":[(a,b) for a in AS for b in rng(-68,-8)],"S4":[(a,b) for a in AS for b in rng(-77,-33)],"S5":[(a,b) for a in AS for b in rng(-137,-84)],"S6":[(a,b) for a in AS for b in(-111,-110)],"S7":[(a,b) for a in AS for b in rng(-400,300) if slp[0]-2<=a-b<=slp[1]+2]}
fl=lambda q:q.numerator//q.denominator; memo={}
for k,ab in SC.items():
    jv=next(v for q,v in o["scenarios"].items() if q.startswith(k)); c0=min(a-b for a,b in ab);c1=max(a-b for a,b in ab)
    pr=[(cl(Lo)if k!="S7" else fl(max(Lo,bd["pre_lo_sleep"])))-2,min(cl(bd["pre_up"])+2,cl(bd["post_up"])+2-c0)]; po=[(cl(Lo)+c0 if k!="S7" else fl(bd["post_lo_sleep"]))-2,min(cl(bd["post_up"])+2,cl(bd["pre_up"])+2+c1)]
    al={}
    for i in range(1,13):
        R=pr if i<5 else po; rs=set()
        for t in range(R[0],min(R[1],cl(A2[i-1])+(2 if i==5 else 0))+1):
            if i==5: rs|={res(C0 if a==0 else CA[a],5,t) for a in {a for a,_ in ab}}     # b proven irrelevant by the exhaustive test above
            else:
                if (i,t) not in memo: memo[i,t]={res(C0,i,t,e) for e in(-1,0,1)}
                rs|=memo[i,t]
        al[i]=rs
    same=all(js(al[i])==jv["all_restarts"][str(i)]["results"] for i in al) and [c0,c1]==jv["c_ms"] and pr==jv["V_minus_H_before_F1_ms"] and po==jv["V_minus_H_after_F1_ms"] and len(ab)==jv["pairs_ab"]
    print(k,"c",[c0,c1],"pre",pr,"post",po,"equal JSON",same,"b range",min(b for _,b in ab),max(b for _,b in ab),"pass",[i for i in al if {r[0][0] for r in al[i]}=={"PASS"}],"new",{i:sorted({r[0] for r in al[i]}-{r[0] for r in base[i]}) for i in al if {r[0] for r in al[i]}-{r[0] for r in base[i]}})
if n=="base":
    for i,want in((4,(4,5)),(6,(10,11))):
        w={t:res(C0,i,t)[0][3] for t in range(-400,cl(A2[i-1])+1)}; ch=[(t,w[t-1],w[t]) for t in range(-399,cl(A2[i-1])+1) if w[t]!=w[t-1]]; print("base",i,"within-limit transitions (first theta with new value, old, new)",ch,"verdicts",{res(C0,i,t)[0][0] for t in w})
# F2, restart 11/12 and the guide figures
g2=min(k for k in range(len(X)-1) if X[k]>TR[10][1]-1 and X[k+1]>1797360909545); jf=o["restart11_with_F2"]
ev=[g for g in json.load(open(H+"Desktop/devpulse/docs/verification/nfr-062-tb/a3/results/a3_clock_events.json")).items()]
best=None
for g in range(len(X)-1):
    if TR[10][1]<=X[g+1] and X[g]<TR[10][1]+75000 and abs((X[g+1]-X[g]-10000)-20)<=4: best=g; print("F2 candidate gap",X[g]-TR[10][1],X[g+1]-TR[10][1],X[g+1]-X[g]-10000)
for g in range(len(X)-1):
    if TR[10][1]<=X[g] and X[g]<TR[10][1]+75000 and abs((X[g+1]-X[g]-10000)-20)<=4:
        w=set()
        for a in range(jf["VM_step_ms"][0],jf["VM_step_ms"][1]+1):
            C=codes(lambda t,a=a,g=g:-a if t>X[g] else 0); w|={res(C,11,t) for t in range(jf["theta_ms"][0],jf["theta_ms"][1]+1)}
        print("restart 11 with F2 equal JSON",js(w)==jf["results"],"before S12-8:",X[g+1]<TR[11][0]-8000)
for i in range(6,13):
    r0={r[0][0] for r in base[i]}; t=cl(Lo)
    while t>-2000 and {res(C0,i,t-1)[0][0]}==r0: t-=1
    up=all({res(C0,i,q)[0][0]}==r0 for q in range(cl(Lo),cl(A2[i-1])+1)); print("guide",i,t,up,o["after_F1"][str(i)]["same_verdict_ms"][0]==t,end=" ; ")
own={res(C0,12,t,e) for t in range(cl(A3[11])-2,cl(A2[11])+1) for e in(-1,0,1)}; print("\nrestart 12 own range",f(A3[11]),f(A2[11]),{r[0] for r in own}=={r[0] for r in base[12]})
