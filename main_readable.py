# main_readable.py -- Perintah #004 Fase B, rebuild v2 (AGEN-5).
# Integrasi COMPACT (nama pendek, satu generator, satu eval berparameter)
# tapi terstruktur. main.py (<=4096) dibuat dgn:
#   node cli/makefun.mjs compress main_readable.py --out main.py
# Ukuran: readable penuh (~30 KB) TIDAK muat (compress LZMA -> 9.321 B),
# jadi file ini compact (~9 KB). Logika SAMA (terverifikasi: G ==
# gen_moves AGEN-1 600/600; E == eval_with MOB3 300/300; determinisme 2x).
# PETA MODUL: I,STEP,JUMP,N,P = geometri+parse AGEN-1; G,X = generator
# Cosmo (SATU generator utk pohon search DAN mobilitas len(G); set langkah
# == gen_moves AGEN-1, jadi gen_moves/apply_move tak diduplikasi); E = eval
# AGEN-3 MOB3 (g=None -> tanpa mobilitas/fallback murah; g=daftar langkah
# -> MOB3 penuh/daun tenang+contempt+root; endgame <=3 bidak = material);
# H,Z = Zobrist Cosmo (seed tetap); T,O,D,Q,A,R,S = state+ordering+draw/
# contempt+quiescence+negamax+root+search Cosmo Fase B; post/choose/loop =
# driver starter (urllib). BUDGET = node TETAP (bukan jam; clock_left_ms
# TIDAK PERNAH dipakai). Deterministik: seed tetap, state segar tiap call.
# BUDGET awal 15000 -> direvisi Tahap 3 ke 10000: grade-local @15000
# memakai 356,8/360 dtk jam (99,1%, sisa 3,2 dtk) -- terlalu dekat dgn
# batas; @10000 memberi margin aman di semua variasi jumlah langkah.
import json,os,random,sys,urllib.request as u
BUDGET=10000
# geometri AGEN-1
def I(r,f):
    return -1 if r<0 or r>7 or f<0 or f>7 or (r+f)%2 else r*4+(f//2 if r%2==0 else (f-1)//2)
STEP,JUMP=[],[]
for i in range(32):
    r,f=i//4,2*(i%4)+(i//4&1);s=[];j=[]
    for dr in (1,-1):
        for df in (1,-1):
            n=I(r+dr,f+df)
            if n>=0:
                s.append((dr,n));l=I(r+2*dr,f+2*df)
                if l>=0:j.append((dr,n,l))
    STEP.append(tuple(s));JUMP.append(tuple(j))
def N(i):return chr(97+2*(i%4)+(i//4&1))+str(i//4+1)
FWD=(1,-1)  # dr maju man, diindeks side (0=Black,1=White)
def P(s):
    """env string -> [bm,bk,wm,wk], side, ncp."""
    p=s.split();b=[0,0,0,0]
    for i,h in enumerate(p[0][:32]):
        if h in 'bBwW':b['bBwW'.index(h)]|=1<<i
    return b,p[1],int(p[2]) if len(p)>2 else 0
# generator Cosmo
def X(b,side,sq,king,path,caps,out):
    # Rantai tangkap (DFS); hanya rantai MAKSIMAL; promosi akhiri langkah.
    opp=(b[2]|b[3]) if side==0 else (b[0]|b[1])
    occ=b[0]|b[1]|b[2]|b[3];fwd=FWD[side];ext=False
    for dr,mid,land in JUMP[sq]:
        if not king and dr!=fwd:continue
        if not (opp>>mid)&1 or (occ>>land)&1:continue
        ext=True;n=b[:]
        n[2-2*side]&=~(1<<mid);n[3-2*side]&=~(1<<mid)
        v=300 if (b[3-2*side]>>mid)&1 else 100
        n[2*side+king]&=~(1<<sq);n[2*side+king]|=1<<land
        if not king and land//4==(7 if side==0 else 0):
            n[2*side]&=~(1<<land);n[2*side+1]|=1<<land
            out.append((path+[land],n,caps+[v]))
        else:X(n,side,land,king,path+[land],caps+[v],out)
    if not ext and caps:out.append((path,b,caps))
def G(B,side):
    # Tangkapan wajib; bila tak ada, langkah tenang.
    cap=[]
    for k in (0,1):
        bb=B[2*side+k]
        while bb:
            l=bb&-bb;sq=l.bit_length()-1;bb^=l;raw=[]
            X(B,side,sq,bool(k),[sq],[],raw);at=300 if k else 100
            for pa,nP,cp in raw:cap.append((''.join(N(i) for i in pa),nP,sum(cp),max(cp),at))
    if cap:return cap
    occ=B[0]|B[1]|B[2]|B[3];fwd=FWD[side];q=[]
    for k in (0,1):
        bb=B[2*side+k]
        while bb:
            l=bb&-bb;sq=l.bit_length()-1;bb^=l;at=300 if k else 100
            for dr,j in STEP[sq]:
                if not k and dr!=fwd:continue
                if (occ>>j)&1:continue
                n=B[:];n[2*side+k]&=~(1<<sq);n[2*side+k]|=1<<j
                if not k and j//4==(7 if side==0 else 0):
                    n[2*side]&=~(1<<j);n[2*side+1]|=1<<j
                q.append((N(sq)+N(j),n,0,0,at))
    return q

# eval AGEN-3 MOB3
# g=None -> tanpa mobilitas (fallback murah); g=daftar langkah ->
# MOB3 penuh (daun tenang+contempt+root). Endgame <=3 bidak = material.
# CENTER 0x666600; BACK=(rank1,rank8); RANK[r]=0xF<<(4r).
BACK=(0xF,0xF0000000)
def E(B,side,g=None):
    mm=B[2*side];kk=B[2*side+1];om=B[2-2*side];ok=B[3-2*side]
    ma=mm|kk;oa=om|ok
    mat=100*(mm.bit_count()-om.bit_count())+300*(kk.bit_count()-ok.bit_count())
    if ma.bit_count()<=3 and oa.bit_count()<=3:return mat
    ce=5*((ma&0x666600).bit_count()-(oa&0x666600).bit_count())
    ba=10*((mm&BACK[side]).bit_count()-(om&BACK[1-side]).bit_count())
    rk=0
    for r in range(8):
        a=r if side==0 else 7-r;m=0xF<<(4*r)
        rk+=a*(mm&m).bit_count()-(7-a)*(om&m).bit_count()
    rk*=3
    if g is None:return mat+ce+ba+rk
    return mat+ce+ba+rk+3*(len(g)-len(G(B,1-side)))
# Zobrist
_z=random.Random(0x71CC20261201)
Z=tuple(tuple(_z.getrandbits(64) for _ in range(32)) for _ in range(4))
ZS=_z.getrandbits(64)
def H(B,side):
    h=0
    for p in range(4):
        bb=B[p];k=Z[p]
        while bb:
            l=bb&-bb;h^=k[l.bit_length()-1];bb^=l
    if side:h^=ZS
    return h
# state search
class BE(Exception):pass
class T:
    # b=budget n=nodes tt ki=killers hi=history th=tt_hits cu=cutoffs
    # qn=qnodes rs=root_side co=contempt.
    __slots__=("b","n","tt","ki","hi","th","cu","qn","rs","co")
    def __init__(self,b):
        self.b=b;self.n=0;self.tt={};self.ki=[[None,None] for _ in range(129)]
        self.hi={};self.th=0;self.cu=0;self.qn=0;self.rs=0;self.co=False
def O(t,gen,side,ply,tm):
    # Urutan: TT, tangkap MVV-LVA, killer, history.
    if ply<=128:k1,k2=t.ki[ply]
    else:k1=k2=None
    hi=t.hi
    def kf(m):
        mv,_,ct,cv,at=m
        if mv==tm:return (0,0)
        if ct:return (1,-(cv*4096+ct*16-at))
        if mv==k1:return (2,0)
        if mv==k2:return (2,-1)
        return (3,-hi.get((side,mv),0))
    return sorted(gen,key=kf)
def D(t,side):
    # Repetisi=seri; contempt: root unggul -> -30 root / +30 lawan.
    if not t.co:return 0
    return -30 if side==t.rs else 30

# quiescence
# Tangkap paksa sampai tenang, lalu eval_full. Budget/plafon habis ->
# eval_quiet (murah, tanpa abort). Tanpa stand-pat di node tangkap.
def Q(t,B,side,al,be,ply,qp,path):
    if t.n>=t.b:return E(B,side)
    t.n+=1;t.qn+=1
    k=H(B,side)
    if k in path:return D(t,side)
    if qp>=32:return E(B,side)
    gen=G(B,side)
    if not gen:return -100000+ply
    if gen[0][2]==0:return E(B,side,gen)
    best=-10**9;path.add(k)
    try:
        for mv,nP,_,_,_ in O(t,gen,side,ply,None):
            s=-Q(t,nP,1-side,-be,-al,ply+1,qp+1,path)
            if s>best:best=s
            if s>al:al=s
            if al>=be:t.cu+=1;break
    finally:path.discard(k)
    return best
# negamax
def A(t,B,side,d,al,be,ply,path):
    if t.n>=t.b:raise BE
    t.n+=1
    k=H(B,side)
    if k in path:return D(t,side)
    if d==0:return Q(t,B,side,al,be,ply,0,path)
    tm=None;e=t.tt.get(k)
    if e is not None:
        ed,ef,ev,em=e;tm=em
        if ed>=d:
            t.th+=1
            if ef==0:return ev
            if ef==1 and ev>al:al=ev
            elif ef==2 and ev<be:be=ev
            if al>=be:return ev
    gen=G(B,side)
    if not gen:return -100000+ply
    ao=al;best=-10**9;bm=None;path.add(k)
    try:
        for mv,nP,ct,_,_ in O(t,gen,side,ply,tm):
            s=-A(t,nP,1-side,d-1,-be,-al,ply+1,path)
            if s>best:best=s;bm=mv
            if s>al:al=s
            if al>=be:
                t.cu+=1
                if ct==0:
                    ki=t.ki[ply] if ply<=128 else None
                    if ki is not None and ki[0]!=mv:ki[1]=ki[0];ki[0]=mv
                    t.hi[(side,mv)]=t.hi.get((side,mv),0)+d*d
                break
    finally:path.discard(k)
    if best<=ao:f=2
    elif best>=be:f=1
    else:f=0
    o=t.tt.get(k)
    if o is None or d>=o[0]:t.tt[k]=(d,f,best,bm)
    return best
def R(t,B,side,d,rm):
    al=-10**9;be=10**9;best=-10**9;bm=rm[0][0];path={H(B,side)}
    for mv,nP,_,_,_ in rm:
        s=-A(t,nP,1-side,d-1,-be,-al,1,path)
        if s>best:best=s;bm=mv
        if s>al:al=s
    return best,bm
def S(B,side,bu):
    # Iterative deepening sampai budget habis; kembalikan depth terakhir.
    bu=min(int(bu),150000);t=T(max(bu,0))
    gen=G(B,side)
    if not gen:return ("",-100000)
    t.rs=side;t.co=E(B,side,gen)>=50
    rm=O(t,gen,side,0,None);bm=rm[0][0];bs=E(B,side,gen)
    if bu<=0:return (bm,bs)
    t.n=1;d=1
    while d<=64:
        if t.n>=t.b:break
        try:s,mv=R(t,B,side,d,rm)
        except BE:break
        bs,bm=s,mv
        if bs>=100000-128:break
        rm=O(t,G(B,side),side,0,bm);d+=1
    return (bm,bs)
# driver
ENV=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("no env")
def post(p,bo):
    req=u.Request(ENV+p,data=json.dumps(bo).encode(),headers={"content-type":"application/json"})
    try:
        with u.urlopen(req) as r:return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{p}: HTTP {e.code}")
def choose(pos,legal):
    B,s,_=P(pos);side=0 if s=="b" else 1
    mv,_=S(B,side,BUDGET)
    return mv if mv in legal else legal[0]
if __name__=="__main__":
    while True:
        g=post("/game",{})
        if g["status"]=="done":break
        while g["status"]=="your_move":
            g=post("/move",{"game":g["game"],"move":choose(g["position"],g["legal_moves"])})
