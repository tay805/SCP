// ===================== Arm F (FAST_PROTOCOL.md): long-jump connected repair =====================
// Included by fast.cpp. Starts from the B0 plan. No global B1 clean-up as a first stage.
// Pass: walk along the current plan Q; from the current configuration Q_s try to reach Q_t (t = s + J, J adaptive,
// large) with a connection-filtered PIBT step inside a LaCAM-style DFS, depth bounded by min(t-s-1, lb + slack),
// where lb = max_i dist(Q_s[i], Q_t[i]). On success the stretch s..t is replaced and J doubles; on failure J halves;
// at J = Jmin a failure copies one original step. After each pass: linear clean-up (cut loops, merge steps).
// Repeat passes until no pass shortens the plan (maxStall) or the CPU cap.
#include <sstream>
struct FParams { // FROZEN defaults (chosen on development runs v1-v15, see out/fast_dev_*); no command-line parameters needed
  int J0 = 100000, Jmax = 100000, Jmin = 8, slackMin = 4, callsPerStep = 10, maxStall = 2, treeCap = 5000; double slackFrac = 1.0; int clean = 1;
  int retime = 1, rtW0 = 0, rtWmin = 16, jump = 1, rnd = 1, rtEvery = 50, wp = 3, p2wp = 2; double p2switch = 0.25, jumpFrac = 0.1; int p2sel = 0, p2maxw = 64, p2bud = 3; };
double tWp = 0; FParams FP; double T0F = 0, FCAP = 600; long fCalls = 0, fSearch = 0, fSucc = 0, fCopy = 0; double tJump = 0, tClean = 0, tApsp = 0;
inline bool timeUp() { return cpu() - T0F > FCAP; }
int lbc(const C& a, const C& b) { int m = 0; for (int i = 0; i < n; i++) m = max(m, dd(a[i], b[i])); return m; }
// same search as SHORTEN windowSearch, with an explicit depth bound maxg and a CPU-cap check
bool jumpSearch(const C& A, const C& B, int maxg, int budget, vector<C>& path) {
  auto lb = [&](const C& q) { return lbc(q, B); };
  if (lb(A) > maxg) return false;
  Drow.resize(n); for (int i = 0; i < n; i++) Drow[i] = &APSP[(size_t)B[i] * V];
  vector<float> p0(n); int mx = 1; for (int i = 0; i < n; i++) mx = max(mx, (int)Drow[i][A[i]]); for (int i = 0; i < n; i++) p0[i] = Drow[i][A[i]] / (float)(mx + 1);
  auto upd = [&](vector<float> p, const C& q) { for (int i = 0; i < n; i++) { if (q[i] != B[i]) p[i] += 1; else p[i] -= floor(p[i]); } return p; };
  auto mkord = [&](const vector<float>& p) { vector<int> o(n); iota(o.begin(), o.end(), 0); sort(o.begin(), o.end(), [&](int x, int y) { return p[x] > p[y]; }); return o; };
  deque<WN> H; unordered_map<C, int, VH> ex; H.push_back({A, -1, 0, p0, mkord(p0), {{}}}); ex[A] = 0; vector<int> st{0}; int calls = 0; fSearch++;
  while (st.size() && calls < budget) {
    int id = st.back(); WN& x = H[id];
    if (x.q == B) { for (int j = id; j >= 0; j = H[j].par) path.push_back(H[j].q); reverse(path.begin(), path.end()); return true; }
    if (x.tree.empty() || x.g >= maxg) { st.pop_back(); continue; }
    auto c = x.tree.front(); x.tree.pop_front();
    if ((int)c.size() < n && (int)x.tree.size() < FP.treeCap) { int i = x.ord[c.size()]; auto vs = P[x.q[i]]; vs.push_back(x.q[i]); shuffle(vs.begin(), vs.end(), rng); for (int v : vs) { auto d = c; d.push_back({i, v}); x.tree.push_back(d); } }
    calls++; fCalls++;
    if ((calls & 63) == 0 && timeUp()) return false;
    C o; if (!step(x.q, x.ord, o, c)) continue;
    if (x.g + 1 + lb(o) > maxg) continue;
    auto it = ex.find(o); if (it != ex.end() && H[it->second].g <= x.g + 1) continue;
    auto p = upd(x.pri, o); int nid = H.size(); int g1 = x.g + 1; H.push_back({o, id, g1, p, mkord(p), {{}}}); ex[o] = nid; st.push_back(nid);
  }
  return false;
}

// ---- Re-timing (action-dependency order, as soon as possible, connection kept) ----
// Within [a,b], each robot keeps its own sequence of cells (waits removed) and every cell keeps the order in which
// robots visit it in the current plan. Each step, every robot whose next move is allowed (the previous visitor of the
// target cell has left, the cell is free or being vacated this step, no swap) moves; rotations of >= 3 robots move
// together. If the resulting configuration is disconnected, moves are added one unit at a time with a connection check.
// Fails (keeps the old segment) if some step admits no move or the result is not shorter.
long rtTried = 0, rtOk = 0, rtBatchFail = 0; double tRetime = 0;
bool retime(const vector<C>& Q, int a, int b, vector<C>& out) {
  rtTried++;
  vector<vector<int>> path(n), ptime(n);
  for (int i = 0; i < n; i++) { path[i] = {Q[a][i]}; ptime[i] = {a}; for (int t = a + 1; t <= b; t++) if (Q[t][i] != Q[t - 1][i]) { path[i].push_back(Q[t][i]); ptime[i].push_back(t); } }
  // per cell visits (enter time, robot, index)
  static vector<vector<array<int, 3>>> vis; vis.assign(V, {});
  for (int i = 0; i < n; i++) for (size_t k = 0; k < path[i].size(); k++) vis[path[i][k]].push_back({ptime[i][k], i, (int)k});
  for (auto& vv : vis) if (vv.size() > 1) sort(vv.begin(), vv.end());
  vector<vector<pair<int, int>>> dep(n);  // dep[i][k] = (j, kj): robot j must have made move kj+1 (left its visit kj) before robot i makes move k
  for (int i = 0; i < n; i++) { dep[i].assign(path[i].size(), {-1, -1});
    for (size_t k = 1; k < path[i].size(); k++) { auto& vv = vis[path[i][k]]; int best = -1;
      for (int z = 0; z < (int)vv.size(); z++) { if (vv[z][0] < ptime[i][k]) best = z; else break; }
      if (best >= 0 && vv[best][1] != i) dep[i][k] = {vv[best][1], vv[best][2]}; } }
  vector<int> e(n, 0), m(n); for (int i = 0; i < n; i++) m[i] = path[i].size() - 1;
  C cur = Q[a]; out.assign(1, cur); int maxLen = b - a - 1;
  vector<int> occC(V, -1), occN(V, -1); vector<char> mv(n);
  auto depOK = [&](int i) { auto d = dep[i][e[i] + 1]; if (d.first < 0) return true; int j = d.first; return e[j] + mv[j] >= d.second + 1; };
  while (true) {
    bool done = true; for (int i = 0; i < n; i++) if (e[i] < m[i]) { done = false; break; }
    if (done) break;
    if ((int)out.size() - 1 >= maxLen) { for (int x : cur) occC[x] = -1; return false; }
    for (int i = 0; i < n; i++) occC[cur[i]] = i;
    vector<int> ord; for (int i = 0; i < n; i++) if (e[i] < m[i]) ord.push_back(i);
    sort(ord.begin(), ord.end(), [&](int x, int y) { return ptime[x][e[x] + 1] < ptime[y][e[y] + 1]; });
    C np; bool any = false;
    for (int mode = 0; mode < 2 && !any; mode++) {  // mode 0: batch, one connection check; mode 1: unit by unit
      np = cur; fill(mv.begin(), mv.end(), 0); vector<int> claimed;
      auto tryCommit = [&](const vector<int>& unit) {  // unit = robots moving together
        for (int i : unit) { mv[i] = 1; int x = path[i][e[i] + 1]; occN[x] = i; np[i] = x; claimed.push_back(x); }
        if (mode == 1 && !conn(np)) { for (int i : unit) { mv[i] = 0; occN[np[i]] = -1; np[i] = cur[i]; } return false; }
        return true; };
      bool changed = true;
      while (changed) { changed = false;
        vector<int> blk(n, -1);
        for (int i : ord) { if (mv[i] || !depOK(i)) continue; int x = path[i][e[i] + 1];
          if (occN[x] >= 0) continue; int o = occC[x];
          if (o >= 0 && o != i && !mv[o]) { blk[i] = o; continue; }
          if (o >= 0 && mv[o] && np[o] == cur[i]) continue;  // swap
          if (tryCommit({i})) changed = true; }
        if (!changed) {  // rotations: cycles in the blocked-by relation, length >= 3
          vector<int> col(n, 0);
          for (int i : ord) { if (blk[i] < 0 || col[i]) continue; vector<int> chain; int u = i;
            while (u >= 0 && blk[u] >= 0 && col[u] == 0) { col[u] = 1; chain.push_back(u); u = blk[u]; }
            if (u >= 0 && col[u] == 1) { vector<int> cyc; bool in = false; for (int z : chain) { if (z == u) in = true; if (in) cyc.push_back(z); }
              if (cyc.size() >= 3) { bool okc = true; for (int z : cyc) if (mv[z] || occN[path[z][e[z] + 1]] >= 0) okc = false; if (okc && tryCommit(cyc)) changed = true; } }
            for (int z : chain) col[z] = 2; } } }
      bool anyMove = false; for (int i = 0; i < n; i++) if (mv[i]) anyMove = true;
      if (anyMove && (mode == 1 || conn(np))) any = true;
      else if (mode == 0 && anyMove) rtBatchFail++;
      for (int x : claimed) occN[x] = -1;
    }
    for (int x : cur) occC[x] = -1;
    if (!any) return false;
    for (int i = 0; i < n; i++) if (mv[i]) e[i]++;
    cur = np; out.push_back(cur);
  }
  if (cur != Q[b]) return false;
  rtOk++; return (int)out.size() - 1 < b - a;
}
vector<C> retimePass(const vector<C>& Qp, int W0, int Wmin) {
  double t0 = cpu(); int L = Qp.size() - 1; vector<C> R{Qp[0]}; int s = 0; int W = W0 > 0 ? W0 : L;
  while (s < L) {
    if (timeUp()) { for (int k = s + 1; k <= L; k++) R.push_back(Qp[k]); break; }
    int t = min(L, s + W); vector<C> seg;
    if (t - s >= 2 && retime(Qp, s, t, seg)) { for (size_t k = 1; k < seg.size(); k++) R.push_back(seg[k]); s = t; W = min(W0 > 0 ? W0 : L, W * 2); }
    else if (W > Wmin) W = max(Wmin, W / 2);
    else { for (int k = s + 1; k <= t; k++) R.push_back(Qp[k]); s = t; }
  }
  tRetime += cpu() - t0; return R;
}

// one forward wait-removal sweep starting at index t0 (same move rule as SHORTEN's waitPull)
bool waitPullFrom(vector<C>& pl, int t0) { bool ch = false; int L = pl.size(); static vector<int> occ; occ.assign(V, -1);
  for (int t = max(0, t0); t + 2 < L; t++) { C& a = pl[t]; C& b = pl[t + 1]; C& c = pl[t + 2]; bool built = false;
    for (int i = 0; i < n; i++) { int u = a[i]; if (b[i] != u || c[i] == u) continue; int v = c[i];
      if (!built) { for (int j = 0; j < n; j++) occ[b[j]] = j; built = true; }
      if (occ[v] >= 0) continue; b[i] = v; if (conn(b)) { occ[u] = -1; occ[v] = i; ch = true; } else b[i] = u; }
    if (built) for (int j = 0; j < n; j++) occ[b[j]] = -1; }
  return ch; }
bool jumpCut = false;
vector<C> jumpPass(const vector<C>& Qp) {
  double t0 = cpu(); int L = Qp.size() - 1; vector<C> R{Qp[0]}; int s = 0, J = FP.J0;
  while (s < L) {
    if (timeUp() || tJump + (cpu() - t0) > FP.jumpFrac * FCAP) { for (int k = s + 1; k <= L; k++) R.push_back(Qp[k]); jumpCut = true; break; }
    int t = min(L, s + J); const C& A = R.back(); int l = lbc(A, Qp[t]);
    int maxg = min(t - s - 1, l + max(FP.slackMin, (int)(FP.slackFrac * l)));
    vector<C> path; bool ok = false;
    if (l <= maxg) ok = jumpSearch(A, Qp[t], maxg, FP.callsPerStep * max(maxg, 1), path);
    if (ok) { for (size_t k = 1; k < path.size(); k++) R.push_back(path[k]); s = t; J = min(FP.Jmax, J * 2); fSucc++; }
    else if (J > FP.Jmin) J = max(FP.Jmin, J / 2);
    else { R.push_back(Qp[s + 1]); s++; fCopy++; }
  }
  tJump += cpu() - t0; return R;
}
void linClean(vector<C>& pl) { double t0 = cpu(); while (true) { bool a = cutLoops(pl); bool b = mergeSteps(pl); if (!(a || b)) break; } tClean += cpu() - t0; }
void fastF(const vector<C>& B0, double b0cpu, int lbv, const string& prefix, double cap, int argc, char** argv) {
  for (int k = 7; k < argc; k++) { string s = argv[k]; auto e = s.find('='); if (e == string::npos) continue; string key = s.substr(0, e); double val = atof(s.substr(e + 1).c_str());
    if (key == "J0") FP.J0 = val; else if (key == "Jmax") FP.Jmax = val; else if (key == "Jmin") FP.Jmin = val; else if (key == "slackMin") FP.slackMin = val;
    else if (key == "slackFrac") FP.slackFrac = val; else if (key == "callsPerStep") FP.callsPerStep = val; else if (key == "maxStall") FP.maxStall = val;
    else if (key == "treeCap") FP.treeCap = val; else if (key == "clean") FP.clean = val; else if (key == "retime") FP.retime = val; else if (key == "rtW0") FP.rtW0 = val; else if (key == "rtWmin") FP.rtWmin = val; else if (key == "jump") FP.jump = val; else if (key == "rnd") FP.rnd = val; else if (key == "rtEvery") FP.rtEvery = val; else if (key == "wp") FP.wp = val; else if (key == "p2wp") FP.p2wp = val; else if (key == "p2switch") FP.p2switch = val; else if (key == "jumpFrac") FP.jumpFrac = val; else if (key == "p2sel") FP.p2sel = val; else if (key == "p2bud") FP.p2bud = val; else if (key == "p2maxw") FP.p2maxw = val; else { fprintf(stderr, "unknown param %s\n", key.c_str()); exit(2); } }
  occA_.assign(V, -1); FCAP = cap;
  string c0 = check(B0);
  printf("{\"arm\":\"B0\",\"solved\":1,\"mk\":%zu,\"cpu\":%.3f,\"check\":\"%s\",\"LB\":%d}\n", B0.size() - 1, b0cpu, c0.c_str(), lbv);
  if (prefix.size()) dumpPlan(B0, prefix + "_B0.txt");
  fflush(stdout);
  T0F = cpu(); rng.seed(SEED); apsp(); tApsp = cpu() - T0F;
  vector<C> R = B0; int stall = 0, passes = 0; string stop = "converged"; ostringstream hist; hist << B0.size() - 1;
  while (true) {
    if (timeUp()) { stop = "cap"; break; }
    vector<C> nr = R;
    if (FP.retime) { nr = retimePass(nr, FP.rtW0, FP.rtWmin); hist << ">r" << nr.size() - 1; }
    if (FP.wp) { double t1 = cpu(); for (int k = 0; k < FP.wp && !timeUp(); k++) { if (!waitPull(nr)) break; linClean(nr); } tWp += cpu() - t1; hist << ">w" << nr.size() - 1; }
    if (FP.jump && !timeUp()) { nr = jumpPass(nr); hist << ">j" << nr.size() - 1; }
    passes++;
    if (FP.clean) { linClean(nr); hist << ">c" << nr.size() - 1; }
    bool small = FP.p2switch > 0 && nr.size() > (1.0 - FP.p2switch) * R.size();
    if (nr.size() < R.size()) { R.swap(nr); stall = 0; } else if (++stall >= FP.maxStall) { stop = "converged"; break; }
    if (small || jumpCut) { stop = "converged"; break; }
    if (R.size() - 1 <= (size_t)lbv) { stop = "atLB"; break; }
  }
  // phase 2 (optional): random windows w in {8,16,32,64} as in B2 (depth w-1), linear clean-up after each splice,
  // a re-timing pass every rtEvery splices; stops at the cap, at LB, or when every window is tight (lb >= w)
  long rWin = 0, rSplice = 0;
  if (FP.rnd && stop == "converged") {
    mt19937 r2(SEED); long zeroRun = 0; stop = "cap"; vector<int> selW, selT; vector<double> selCum; bool selDirty = true; int selAge = 0;
    auto tight = [&]() { int L = R.size() - 1; for (int w : WS) { if (w > L) continue; for (int t = 0; t + w <= L; t++) if (lbc(R[t], R[t + w]) < w) return false; } return true; };
    while (!timeUp()) {
      int L = R.size() - 1; if (L <= lbv) { stop = "atLB"; break; }
      if (zeroRun >= 2000) { zeroRun = 0; if (tight()) { stop = "tight"; break; } }
      int w, t, maxg;
      if (FP.p2sel == 0) { w = WS[r2() % 4]; if (w > L) { zeroRun++; continue; } t = r2() % (L - w + 1); maxg = w - 1; }
      else {  // waste-weighted choice: window (t, w) drawn with probability proportional to w - lb(R_t, R_t+w)
        if (selDirty || ++selAge >= 50) { selW.clear(); selT.clear(); selCum.clear(); double cum = 0;
          for (int ww = 8; ww <= FP.p2maxw; ww *= 2) { if (ww > L) break; for (int tt = 0; tt + ww <= L; tt++) { int wst = ww - lbc(R[tt], R[tt + ww]); if (wst >= 1) { cum += wst; selW.push_back(ww); selT.push_back(tt); selCum.push_back(cum); } } }
          selDirty = false; selAge = 0; }
        if (selCum.empty()) { stop = "tight"; break; }
        double u = (r2() / 4294967296.0) * selCum.back(); size_t k = lower_bound(selCum.begin(), selCum.end(), u) - selCum.begin(); if (k >= selCum.size()) k = selCum.size() - 1;
        w = selW[k]; t = selT[k]; if (t + w > L) { selDirty = true; continue; }
        int l = lbc(R[t], R[t + w]); maxg = min(w - 1, l + max(FP.slackMin, (int)(FP.slackFrac * l))); }
      rWin++; long before = fCalls; vector<C> path;
      if (jumpSearch(R[t], R[t + w], maxg, FP.p2bud * w, path) && (int)path.size() - 1 < w) { selDirty = true;
        vector<C> np(R.begin(), R.begin() + t); for (auto& z : path) np.push_back(z); np.insert(np.end(), R.begin() + t + w + 1, R.end());
        R.swap(np); rSplice++; linClean(R);
        if (FP.p2wp) { double t1 = cpu(); for (int k = 0; k < FP.p2wp; k++) { if (!waitPullFrom(R, t - 1)) break; linClean(R); } tWp += cpu() - t1; }
        if (FP.retime && rSplice % FP.rtEvery == 0) { R = retimePass(R, FP.rtW0, FP.rtWmin); linClean(R); } }
      if (fCalls == before) zeroRun++; else zeroRun = 0;
    }
    hist << ">p2:" << R.size() - 1;
  }
  double fcpu = cpu() - T0F; string cF = check(R);
  printf("{\"arm\":\"F\",\"solved\":%d,\"mk\":%zu,\"cpu\":%.3f,\"check\":\"%s\",\"LB\":%d,\"stop\":\"%s\",\"passes\":%d,\"calls\":%ld,\"searches\":%ld,\"jumps_ok\":%ld,\"copies\":%ld,"
         "\"rand_windows\":%ld,\"rand_splices\":%ld,\"t_wp\":%.2f,\"t_apsp\":%.2f,\"t_jump\":%.2f,\"t_clean\":%.2f,\"t_retime\":%.2f,\"rt_tried\":%ld,\"rt_ok\":%ld,\"rt_batchfail\":%ld,\"hist\":\"%s\",\"params\":\"J0=%d Jmax=%d Jmin=%d slackMin=%d slackFrac=%.3f callsPerStep=%d maxStall=%d treeCap=%d clean=%d retime=%d rtW0=%d rtWmin=%d jump=%d rnd=%d rtEvery=%d wp=%d p2wp=%d p2switch=%.3f jumpFrac=%.3f p2sel=%d p2maxw=%d p2bud=%d\"}\n",
         cF == "ok", R.size() - 1, fcpu, cF.c_str(), lbv, stop.c_str(), passes, fCalls, fSearch, fSucc, fCopy, rWin, rSplice, tWp, tApsp, tJump, tClean, tRetime, rtTried, rtOk, rtBatchFail, hist.str().c_str(),
         FP.J0, FP.Jmax, FP.Jmin, FP.slackMin, FP.slackFrac, FP.callsPerStep, FP.maxStall, FP.treeCap, FP.clean, FP.retime, FP.rtW0, FP.rtWmin, FP.jump, FP.rnd, FP.rtEvery, FP.wp, FP.p2wp, FP.p2switch, FP.jumpFrac, FP.p2sel, FP.p2maxw, FP.p2bud);
  if (prefix.size()) dumpPlan(R, prefix + "_F.txt");
  fflush(stdout);
}
