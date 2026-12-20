#include <functional>
#include <array>
// probe: PIBT whose push chains are accepted only if whole team stays connected; optional LaCAM-style DFS
#include <algorithm>
#include <iostream>
#include <vector>
#include <set>
#include <map>
#include <deque>
#include <random>
#include <numeric>
#include <string>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <sys/resource.h>
using namespace std; typedef vector<int> C;
int V,n; vector<vector<int>> P,M; vector<char> madj; // phys, comm
C S,G; vector<vector<int>> D; mt19937 rng;
vector<int> occO,occN,mark; int stamp=0; C Q,N; vector<float> pri; long checks=0;
bool conn(const C&q){ // connectivity of q
  checks++; static vector<int> at; at.resize(V,0); static int st=0; st++;
  for(int x:q) at[x]=st; vector<int> b{q[0]}; at[q[0]]=-st; size_t c=0;
  while(c<b.size()){int u=b[c++]; for(int w:M[u]) if(at[w]==st){at[w]=-st;b.push_back(w);}}
  return b.size()==q.size(); }
C tent; // decided new, undecided old
vector<const unsigned short*> Drow; // F: per-agent distance row to its current target
int budget;
bool pibt(int i,int from){ // from = pusher (or -1)
  int u=Q[i]; vector<pair<float,int>> c;
  for(int v:P[u]) c.push_back({Drow[i][v]+(rng()%1000)/1001.f*0.9f,v});
  c.push_back({Drow[i][u]+(rng()%1000)/1001.f*0.9f,u}); sort(c.begin(),c.end());
  for(auto&pr:c){int v=pr.second; if(occN[v]>=0) continue;
    if(from>=0 && v==Q[from]) continue;            // swap with pusher
    int k=occO[v]; if(k>=0&&k!=i&&N[k]>=0&&N[k]==u) continue; // swap
    if(--budget<0) break;
    occN[v]=i;N[i]=v;tent[i]=v;
    if(k>=0&&k!=i&&N[k]<0){ if(pibt(k,i)) return true; }
    else if(conn(tent)) return true;
    occN[v]=-1;N[i]=-1;tent[i]=u; }
  return false; }
bool step(const C&q,const vector<int>&ord,C&out,const vector<pair<int,int>>&cons){
  Q=q; N.assign(n,-1); tent=q; for(int i=0;i<n;i++)occO[q[i]]=i; bool ok=true;
  for(auto&c:cons){int i=c.first,v=c.second; if(N[i]>=0){ if(N[i]!=v){ok=false;break;} continue;}
    if(occN[v]>=0){ok=false;break;} int k=occO[v]; if(k>=0&&k!=i&&N[k]==q[i]){ok=false;break;}
    occN[v]=i;N[i]=v;tent[i]=v;budget=4000; bool r=(k>=0&&k!=i&&N[k]<0)?pibt(k,i):conn(tent);
    if(!r){occN[v]=-1;N[i]=-1;ok=false;break;} }
  if(ok) for(int i:ord) if(N[i]<0){ budget=4000; if(!pibt(i,-1)){ // must hold
      if(occN[q[i]]>=0){ok=false;break;} N[i]=q[i];occN[q[i]]=i;tent[i]=q[i]; } }
  for(int i=0;i<n;i++){occO[q[i]]=-1; if(N[i]>=0)occN[N[i]]=-1;}
  fill(occN.begin(),occN.end(),-1);
  if(ok&&!conn(N))ok=false; out=N; return ok; }
string check(const vector<C>&pl){ if(pl[0]!=S||pl.back()!=G)return "ends";
  for(size_t t=0;t<pl.size();t++){ set<int> s(pl[t].begin(),pl[t].end()); if((int)s.size()!=n)return "vertex";
    vector<int> q{pl[t][0]}; set<int> seen{pl[t][0]}; while(q.size()){int u=q.back();q.pop_back();for(int w:M[u])if(s.count(w)&&seen.insert(w).second)q.push_back(w);}
    if((int)seen.size()!=n)return "disconnected";
    if(t){map<int,int> o;for(int i=0;i<n;i++)o[pl[t-1][i]]=i;
      for(int i=0;i<n;i++){int a=pl[t-1][i],b=pl[t][i]; if(a==b)continue; if(find(P[a].begin(),P[a].end(),b)==P[a].end())return "edge";
        auto it=o.find(b); if(it!=o.end()&&pl[t][it->second]==a)return "swap";}}} return "ok"; }
double cpu(){rusage r;getrusage(RUSAGE_SELF,&r);return r.ru_utime.tv_sec+r.ru_utime.tv_usec*1e-6;}
struct HN{C q;int par;vector<float> pri;vector<int> ord;deque<vector<pair<int,int>>> tree;};
// ===================== FAST (arm F) built on the SHORTEN helpers; B0 above is r3.cpp unchanged =====================
// Added 2026-12-15 for experiments/explore/SHORTEN_PROTOCOL.md. Everything above this block is r3.cpp unchanged (B0).
#include <unordered_map>
#include <cstdint>
static inline bool padj(int a,int b){return binary_search(P[a].begin(),P[a].end(),b);}
vector<int> occA_;
// one step a->b legal: each robot stays or moves one edge, no swap. (b is a configuration of the plan: distinct cells, connected)
bool legalStep(const C&a,const C&b){
  for(int i=0;i<n;i++) if(a[i]!=b[i]&&!padj(a[i],b[i])) return false;
  bool ok=true; for(int i=0;i<n;i++) occA_[a[i]]=i;
  for(int i=0;i<n&&ok;i++) if(a[i]!=b[i]){int j=occA_[b[i]]; if(j>=0&&j!=i&&b[j]==a[i]) ok=false;}
  for(int i=0;i<n;i++) occA_[a[i]]=-1; return ok; }
struct VH{size_t operator()(const C&c)const{uint64_t h=1469598103934665603ULL;for(int x:c){h^=(uint64_t)x+1;h*=1099511628211ULL;}return h;}};
// (a) cut loops: if a configuration repeats, delete everything between the repeats
bool cutLoops(vector<C>&pl){ vector<C> r; r.reserve(pl.size()); unordered_map<C,int,VH> seen; bool ch=false;
  for(auto&q:pl){ auto it=seen.find(q);
    if(it!=seen.end()){ int k=it->second; for(int j=k+1;j<(int)r.size();j++) seen.erase(r[j]); r.resize(k+1); ch=true; }
    else { seen[q]=r.size(); r.push_back(q);} }
  pl.swap(r); return ch; }
// (b) step merging: Q_t,Q_t+1,Q_t+2 -> Q_t,Q_t+2 whenever Q_t->Q_t+2 is a legal single step
bool mergeSteps(vector<C>&pl){ vector<C> r; r.reserve(pl.size()); bool ch=false;
  for(auto&q:pl){ while(r.size()>=2 && legalStep(r[r.size()-2],q)){r.pop_back();ch=true;} r.push_back(q);} pl.swap(r); return ch; }
// (c) per-robot wait removal: robot waits t->t+1 then moves t+1->t+2; move that move one step earlier if legal
bool waitPull(vector<C>&pl){ bool ch=false; int L=pl.size(); vector<int> occ(V,-1);
  for(int t=0;t+2<L;t++){ C&a=pl[t]; C&b=pl[t+1]; C&c=pl[t+2]; bool built=false;
    for(int i=0;i<n;i++){ int u=a[i]; if(b[i]!=u||c[i]==u) continue; int v=c[i];
      if(!built){for(int j=0;j<n;j++)occ[b[j]]=j; built=true;}
      if(occ[v]>=0) continue;               // shared cell
      b[i]=v; if(conn(b)){ occ[u]=-1; occ[v]=i; ch=true; } else b[i]=u; }
    if(built) for(int j=0;j<n;j++) occ[b[j]]=-1; }
  return ch; }
long cleanupRounds=0;
// ROBUST additions (2026-12-15): seed, deterministic step-call budget, per-instance CPU cap. Defaults reproduce the SHORTEN run.
int SEED=0; long BUDGET=0; double CAPCPU=1e18; bool capped=false;
void cleanup(vector<C>&pl){ for(int it=0;it<1000000;it++){ cleanupRounds++; if(cpu()>CAPCPU){capped=true;break;}
    while(true){ bool c1=cutLoops(pl); bool c2=mergeSteps(pl); if(!c1&&!c2)break; }
    if(!waitPull(pl)) break; } }
// all-pairs shortest path on the physical graph
vector<uint16_t> APSP;
inline int dd(int a,int b){return APSP[(size_t)a*V+b];}
void apsp(){ APSP.assign((size_t)V*V,65535); vector<int> q(V);
  for(int s=0;s<V;s++){ uint16_t*d=&APSP[(size_t)s*V]; int h=0,tl=0; q[tl++]=s; d[s]=0;
    while(h<tl){int u=q[h++]; for(int w:P[u]) if(d[w]==65535){d[w]=d[u]+1;q[tl++]=w;}} } }
// B2 window search: connection-filtered PIBT inside a LaCAM-style DFS, depth bounded by w-1, toward labeled targets B
struct WN{C q;int par;int g;vector<float> pri;vector<int> ord;deque<vector<pair<int,int>>> tree;};
long wsCalls=0;
bool windowSearch(const C&A,const C&B,int w,vector<C>&path,int budget){
  int maxg=w-1;
  auto lb=[&](const C&q){int m=0;for(int i=0;i<n;i++)m=max(m,dd(q[i],B[i]));return m;};
  if(lb(A)>maxg) return false;
  Drow.resize(n); for(int i=0;i<n;i++) Drow[i]=&APSP[(size_t)B[i]*V];
  vector<float> p0(n);int mx=1;for(int i=0;i<n;i++)mx=max(mx,(int)Drow[i][A[i]]);for(int i=0;i<n;i++)p0[i]=Drow[i][A[i]]/(float)(mx+1);
  auto upd=[&](vector<float> p,const C&q){for(int i=0;i<n;i++){ if(q[i]!=B[i])p[i]+=1; else p[i]-=floor(p[i]);}return p;};
  auto mkord=[&](const vector<float>&p){vector<int>o(n);iota(o.begin(),o.end(),0);sort(o.begin(),o.end(),[&](int x,int y){return p[x]>p[y];});return o;};
  deque<WN> H; unordered_map<C,int,VH> ex; H.push_back({A,-1,0,p0,mkord(p0),{{}}}); ex[A]=0; vector<int> st{0}; int calls=0;
  while(st.size()&&calls<budget){ int id=st.back(); WN&x=H[id];
    if(x.q==B){ for(int j=id;j>=0;j=H[j].par) path.push_back(H[j].q); reverse(path.begin(),path.end()); return true; }
    if(x.tree.empty()||x.g>=maxg){st.pop_back();continue;}
    auto c=x.tree.front(); x.tree.pop_front();
    if((int)c.size()<n&&x.tree.size()<5000){int i=x.ord[c.size()];auto vs=P[x.q[i]];vs.push_back(x.q[i]);shuffle(vs.begin(),vs.end(),rng);for(int v:vs){auto d=c;d.push_back({i,v});x.tree.push_back(d);}}
    calls++; wsCalls++;
    C o; if(!step(x.q,x.ord,o,c)) continue;
    if(x.g+1+lb(o)>maxg) continue;
    auto it=ex.find(o); if(it!=ex.end() && H[it->second].g<=x.g+1) continue;
    auto p=upd(x.pri,o); int nid=H.size(); int g1=x.g+1; H.push_back({o,id,g1,p,mkord(p),{{}}}); ex[o]=nid; st.push_back(nid); }
  return false; }
void dumpPlan(const vector<C>&pl,const string&f){ FILE*fp=fopen(f.c_str(),"w"); if(!fp)return; for(auto&z:pl){for(int i=0;i<n;i++)fprintf(fp,i?" %d":"%d",z[i]);fputc('\n',fp);} fclose(fp); }
// fixed B2 settings (set before any run, not tuned): window sizes, node budget per window = BUDGET_PER_W * w PIBT step calls
const int WS[4]={8,16,32,64}; const int BUDGET_PER_W=10;
void postprocess(const vector<C>&B0,double b0cpu,int lbv,const string&prefix,double TL2){
  occA_.assign(V,-1);
  string c0=check(B0);
  printf("{\"arm\":\"B0\",\"solved\":1,\"mk\":%zu,\"cpu\":%.3f,\"check\":\"%s\",\"LB\":%d}\n",B0.size()-1,b0cpu,c0.c_str(),lbv);
  if(prefix.size()) dumpPlan(B0,prefix+"_B0.txt");
  // B1
  double t1=cpu(); vector<C> B1=B0; cleanup(B1); double b1cpu=cpu()-t1; string c1=check(B1);
  printf("{\"arm\":\"B1\",\"solved\":%d,\"mk\":%zu,\"cpu\":%.3f,\"check\":\"%s\",\"LB\":%d,\"rounds\":%ld,\"capped\":%d}\n",c1=="ok",B1.size()-1,b1cpu,c1.c_str(),lbv,cleanupRounds,(int)capped);
  if(prefix.size()) dumpPlan(B1,prefix+"_B1.txt");
  fflush(stdout);
  // B2
  double t2=cpu(); apsp(); rng.seed(SEED); mt19937 r2(SEED); vector<C> pl=B1; long tries=0,succ=0,saved=0,skipped=0; string stop="time"; long zeroRun=0,tightChecks=0;
  // tight(pl): every drawable window has lb >= w, so windowSearch rejects every window at zero cost; more work cannot change the plan
  auto tight=[&](){ int L=pl.size()-1; for(int w:WS){ if(w>L)continue; for(int t=0;t+w<=L;t++){int m=0;for(int i=0;i<n;i++)m=max(m,dd(pl[t][i],pl[t+w][i])); if(m<w)return false;} } return true; };
  while(true){
    if(BUDGET>0){ if(wsCalls>=BUDGET){stop="budget";break;} } else if(!(cpu()-t2<TL2)) {stop="time";break;}
    if(cpu()>CAPCPU){stop="cap";capped=true;break;}
    if(BUDGET>0 && zeroRun>=2000){ zeroRun=0; tightChecks++; if(tight()){stop="tight";break;} }
    int L=pl.size()-1; if(L<WS[0]){stop="short";break;} int w=WS[r2()%4]; if(w>L){skipped++;zeroRun++;continue;}
    long before=wsCalls;
    int t=r2()%(L-w+1); tries++; vector<C> path;
    if(windowSearch(pl[t],pl[t+w],w,path,BUDGET_PER_W*w)){ int k=path.size()-1; if(k<w){
        vector<C> np(pl.begin(),pl.begin()+t); for(auto&z:path)np.push_back(z); np.insert(np.end(),pl.begin()+t+w+1,pl.end());
        pl.swap(np); succ++; saved+=w-k; cleanup(pl);} }
    if(wsCalls==before) zeroRun++; else zeroRun=0; }
  double b2cpu=cpu()-t2; string c2=check(pl);
  printf("{\"arm\":\"B2\",\"solved\":%d,\"mk\":%zu,\"cpu\":%.3f,\"check\":\"%s\",\"LB\":%d,\"windows\":%ld,\"splices\":%ld,\"saved_in_windows\":%ld,\"skipped\":%ld,\"pibt_calls\":%ld,\"stop\":\"%s\",\"seed\":%d,\"budget\":%ld,\"capped\":%d,\"tight_checks\":%ld}\n",c2=="ok",pl.size()-1,b2cpu,c2.c_str(),lbv,tries,succ,saved,skipped,wsCalls,stop.c_str(),SEED,BUDGET,(int)capped,tightChecks);
  if(prefix.size()) dumpPlan(pl,prefix+"_B2.txt");
  fflush(stdout); }
#include "fast_f_frozen.inc"
int main(int a,char**v){ int mode=atoi(v[1]); double TL=atof(v[2]); rng.seed(atoi(v[3])); SEED=atoi(v[3]); int E;
  cin>>V>>E;P.resize(V);M.resize(V);while(E--){int x,y;cin>>x>>y;if(x!=y){P[x].push_back(y);P[y].push_back(x);}}
  cin>>E;while(E--){int x,y;cin>>x>>y;if(x!=y){M[x].push_back(y);M[y].push_back(x);}}
  for(auto*A:{&P,&M})for(auto&l:*A){sort(l.begin(),l.end());l.erase(unique(l.begin(),l.end()),l.end());}
  cin>>n;S.resize(n);G.resize(n);for(int&x:S)cin>>x;for(int&x:G)cin>>x;
  occO.assign(V,-1);occN.assign(V,-1);D.assign(n,vector<int>(V,1e6));
  for(int i=0;i<n;i++){D[i][G[i]]=0;deque<int>q{G[i]};while(q.size()){int u=q.front();q.pop_front();for(int w:P[u])if(D[i][w]>1e5){D[i][w]=D[i][u]+1;q.push_back(w);}}}
  if(!conn(S)||!conn(G)){puts("BADINSTANCE");return 0;} double t0=cpu();
  auto h=[&](const C&q){long s=0;for(int i=0;i<n;i++)s+=D[i][q[i]];return s;};
  auto mkord=[&](const vector<float>&p){vector<int>o(n);iota(o.begin(),o.end(),0);sort(o.begin(),o.end(),[&](int x,int y){return p[x]>p[y];});return o;};

  // rally-sort-disperse
  vector<array<int,4>> cyc; // 4-cycles
  auto adj=[&](int x,int y){return binary_search(P[x].begin(),P[x].end(),y);};
  map<pair<int,int>,vector<int>> e2c;
  for(int u=0;u<V;u++)for(int x:P[u])for(int y:P[u])if(x<y)for(int w:P[x])if(w>u&&adj(w,y)&&u<x&&u<y){cyc.push_back({u,x,w,y});}
  for(int c=0;c<(int)cyc.size();c++)for(int j=0;j<4;j++){int x=cyc[c][j],y=cyc[c][(j+1)%4];e2c[{min(x,y),max(x,y)}].push_back(c);}
  int tries=0,fr=0,fs=0; vector<C> bestp; double tfirst=-1;
  while(cpu()-t0<TL && tries<(bestp.empty()?100000:20)){ tries++; int r=rng()%V; vector<int> d(V,1e6);deque<int>q{r};d[r]=0;vector<int> order;
    while(q.size()){int u=q.front();q.pop_front();order.push_back(u);for(int w:P[u])if(d[w]>1e5){d[w]=d[u]+1;q.push_back(w);}}
    if((int)order.size()<n)continue; set<int> B(order.begin(),order.begin()+n);
    for(int i=0;i<n;i++)D[i]=d;

    vector<int> rk(V,0);for(int i=0;i<(int)order.size();i++)rk[order[i]]=i; for(int i=0;i<V;i++)if(d[i]>1e5)rk[i]=1e6;
    auto rally=[&](C c,vector<C>&pl){ pl={c}; vector<int> occ(V,-1);for(int i=0;i<n;i++)occ[c[i]]=i;
      for(int it=0;it<40*V;it++){ if(cpu()-t0>TL)return false; int in=0;for(int x:c)in+=B.count(x);if(in==n)return true;
        // cut vertices of comm graph restricted to team
        vector<int> id(V,-1),low(V,0);vector<char> cut(V,0);int T=0;function<void(int,int)> f=[&](int u,int p){id[u]=low[u]=T++;int k=0;for(int w:M[u])if(occ[w]>=0&&w!=p){if(id[w]>=0)low[u]=min(low[u],id[w]);else{k++;f(w,u);low[u]=min(low[u],low[w]);if(p>=0&&low[w]>=id[u])cut[u]=1;}}if(p<0&&k>1)cut[u]=1;};f(c[0],-1);
        vector<int> xs;for(int x:c)if(!cut[x]&&!B.count(x))xs.push_back(x); if(xs.empty())for(int x:c)if(!cut[x])xs.push_back(x);
        sort(xs.begin(),xs.end(),[&](int p,int q){return rk[p]>rk[q];}); bool done=false;
        for(int xi=0;xi<(int)xs.size()&&xi<25&&!done;xi++){int x=xs[xi],ag=occ[x];occ[x]=-1;
          vector<int> par(V,-2);deque<int>qq{x};par[x]=-1;int y=-1;vector<int> near(V,0);for(int z:c)if(z!=x)for(int w:M[z])near[w]=1;
          while(qq.size()){int u=qq.front();qq.pop_front();if(occ[u]<0&&u!=x&&near[u]&&(y<0||rk[u]<rk[y]))y=u;for(int w:P[u])if(par[w]==-2&&(occ[w]>=0||near[w])){par[w]=u;qq.push_back(w);}}
          if(y<0||rk[y]>=rk[x]){occ[x]=ag;continue;}
          vector<int> pa;for(int u=y;u!=-1;u=par[u])pa.push_back(u);reverse(pa.begin(),pa.end()); occ[x]=ag; size_t pos=0;
          while(pos+1<pa.size()){size_t e=pos+1;while(occ[pa[e]]>=0)e++; for(size_t j=e;j>pos;j--){int i=occ[pa[j-1]];occ[pa[j]]=i;c[i]=pa[j];occ[pa[j-1]]=-1;} pl.push_back(c);pos=e;
            // restore: cells between old pos and e are refilled by the shift
          }
          done=true; }
        if(!done)return false; }
      return false; };
    vector<C> a1,b1; if(!rally(S,a1)||!rally(G,b1)){fr++;continue;}
    C c=a1.back(),goal=b1.back(); vector<C> mid; bool good=true; vector<int> occ(V,-1);for(int i=0;i<n;i++)occ[c[i]]=i;
    auto swapadj=[&](int x,int y)->bool{ // exchange agents at x,y, everything else restored
      set<vector<int>> regs; for(int c1:e2c[{min(x,y),max(x,y)}])for(int j=0;j<4;j++){int p=cyc[c1][j],q2=cyc[c1][(j+1)%4];for(int c2:e2c[{min(p,q2),max(p,q2)}])if(c2!=c1){set<int> u(cyc[c1].begin(),cyc[c1].end());u.insert(cyc[c2].begin(),cyc[c2].end());if(u.size()==6)regs.insert(vector<int>(u.begin(),u.end()));}}
      vector<vector<int>> R(regs.begin(),regs.end()); vector<int>dm; stable_sort(R.begin(),R.end(),[&](const vector<int>&a,const vector<int>&b){int x1=0,x2=0;for(int z:a)x1+=occ[z]>=0;for(int z:b)x2+=occ[z]>=0;return x1>x2;});
      for(auto&rg:R){ vector<int> st(6);for(int i=0;i<6;i++)st[i]=occ[rg[i]]; int ix=find(rg.begin(),rg.end(),x)-rg.begin(),iy=find(rg.begin(),rg.end(),y)-rg.begin(); auto tg=st;swap(tg[ix],tg[iy]);
        vector<vector<int>> cs; // directed cycles within region
        for(int i=0;i<6;i++){vector<int> pth{i};function<void()> f=[&](){int l=pth.back();if(pth.size()>=4&&adj(rg[l],rg[i]))cs.push_back(pth);for(int k=i+1;k<6;k++)if(adj(rg[l],rg[k])&&find(pth.begin(),pth.end(),k)==pth.end()){pth.push_back(k);f();pth.pop_back();}};f();}
        map<vector<int>,vector<int>> pr; deque<vector<int>> qq{st};pr[st]={}; map<int,bool> cm; bool f=false;
        auto okshape=[&](const vector<int>&z){int m=0;for(int i=0;i<6;i++)if(z[i]>=0)m|=1<<i; auto it=cm.find(m);if(it!=cm.end())return it->second; C cc=c;for(int i=0;i<6;i++)if(z[i]>=0)cc[z[i]]=rg[i];return cm[m]=conn(cc);};
        while(qq.size()&&!f){auto z=qq.front();qq.pop_front(); auto push=[&](vector<int>&w){if(!pr.count(w)&&okshape(w)){pr[w]=z;qq.push_back(w);if(w==tg)f=true;}};
          for(auto&k:cs){auto w=z;int L=k.size();for(int j=0;j<L;j++)w[k[(j+1)%L]]=z[k[j]];push(w);if(f)break;}
          for(int i=0;i<6&&!f;i++)if(z[i]>=0)for(int j=0;j<6;j++)if(z[j]<0&&adj(rg[i],rg[j])){auto w=z;w[j]=z[i];w[i]=-1;push(w);if(f)break;} }
        if(!f)continue; vector<vector<int>> sq;for(auto z=tg;z!=st;z=pr[z])sq.push_back(z);reverse(sq.begin(),sq.end());
        for(auto&z:sq){for(int i=0;i<6;i++)if(z[i]>=0)c[z[i]]=rg[i];mid.push_back(c);} for(int i=0;i<6;i++)occ[rg[i]]=tg[i]; return true; }
      return false; };
    vector<char> fixed(V,0); // place far cells first; keep remaining connected by BFS order (parents earlier)
    vector<int> who(V,-1);for(int i=0;i<n;i++)who[goal[i]]=i;
    for(int j=n-1;j>=0&&good;j--){int cell=order[j],i=who[cell]; vector<int> par(V,-2);deque<int> qq{cell};par[cell]=-1;while(qq.size()){int u=qq.front();qq.pop_front();for(int w:P[u])if(par[w]==-2&&B.count(w)&&!fixed[w]){par[w]=u;qq.push_back(w);}}
      while(c[i]!=cell&&good){int nx=par[c[i]];if(nx<0){good=false;break;}good=swapadj(c[i],nx);} fixed[cell]=1; }
    if(!good){fs++;continue;}
    vector<C> pl=a1;for(auto&z:mid)pl.push_back(z);for(int j=(int)b1.size()-2;j>=0;j--)pl.push_back(b1[j]);
    if(tfirst<0)tfirst=cpu()-t0; if(bestp.empty()||pl.size()<bestp.size()){bestp=pl; fprintf(stderr,"");printf("[try %d rally %zu sort %zu disperse %zu] ",tries,a1.size(),mid.size(),b1.size());}
  }
  int lb=0;{for(int i=0;i<n;i++){vector<int> d(V,1e6);deque<int>q{G[i]};d[G[i]]=0;while(q.size()){int u=q.front();q.pop_front();for(int w:P[u])if(d[w]>1e5){d[w]=d[u]+1;q.push_back(w);}}lb=max(lb,d[S[i]]);}}
  printf("\n%d %s tfirst=%.2f ttot=%.2f mk=%zu LB=%d tries=%d failRally=%d failSort=%d\n",!bestp.empty(),bestp.empty()?"-":check(bestp).c_str(),tfirst,cpu()-t0,bestp.size()?bestp.size()-1:0,lb,tries,fr,fs);
  fflush(stdout); if(!bestp.empty()) fastF(bestp,cpu()-t0,lb,a>5?string(v[5]):string(),a>6?atof(v[6]):600.0,a,v);
  else printf("{\"arm\":\"B0\",\"solved\":0,\"cpu\":%.3f,\"LB\":%d}\n",cpu()-t0,lb);
}
