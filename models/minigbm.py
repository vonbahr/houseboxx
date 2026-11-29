"""Ren Python gradient boosting — fallback när lightgbm saknas."""
import math, random
from collections import Counter
class _Node:
    __slots__ = ("f","thr","left","right","val")
    def __init__(self, val):
        self.val = val; self.f = self.thr = self.left = self.right = None
class GBM:
    def __init__(self, n_estimators=200, learning_rate=0.05, max_depth=4, min_samples=6, seed=42):
        self.n_estimators, self.lr = n_estimators, learning_rate
        self.max_depth, self.min_samples = max_depth, min_samples
        self.rng = random.Random(seed); self.trees, self.base = [], 0.0
        self.feat = None; self.importance = Counter()
    @staticmethod
    def _vecspec(row, feat, cats):
        vec = []
        for name, is_cat in feat:
            v = row.get(name)
            if is_cat:
                vec.append(float(cats[name].index(str(v))) if str(v) in cats[name] else -1.0)
            else:
                try: vec.append(float(v))
                except (TypeError, ValueError): vec.append(float("nan"))
        return vec
    def fit(self, rows, feature_spec):
        self.feat = feature_spec
        self._cats = {n: sorted({str(r.get(n)) for r in rows}) for n, c in feature_spec if c}
        X = [self._vecspec(r, feature_spec, self._cats) for r in rows]
        y = [float(r["target"]) for r in rows]
        self.base = sum(y) / len(y)
        pred = [self.base] * len(y)
        for _ in range(self.n_estimators):
            resid = [y[i] - pred[i] for i in range(len(y))]
            idx = self.rng.sample(range(len(y)), max(1, len(y) // 2))
            tree = self._build([X[i] for i in idx], [resid[i] for i in idx], 0)
            self.trees.append(tree)
            for i in range(len(y)): pred[i] += self.lr * self._ptree(tree, X[i])
        return self
    def _cands(self, vals):
        pts = sorted(v for v in vals if not math.isnan(v))
        if len(pts) < 2: return []
        if len(pts) <= 16: return [(pts[i]+pts[i+1])/2 for i in range(len(pts)-1)]
        lo, hi = pts[0], pts[-1]
        step = (hi - lo) / 32 or 1.0
        out, cur = [], lo + step
        for p in pts:
            while p > cur: out.append(cur); cur += step
        return out
    def _build(self, X, y, depth):
        if depth >= self.max_depth or len(y) < self.min_samples:
            return _Node(sum(y)/len(y) if y else 0.0)
        sse = sum(v*v for v in y); best = None
        for f in range(len(X[0])):
            vals = [x[f] for x in X]
            for thr in self._cands(vals):
                L, R = [], []
                for i in range(len(y)):
                    (L if (not math.isnan(vals[i]) and vals[i] <= thr) else R).append(i)
                if len(L) < self.min_samples or len(R) < self.min_samples: continue
                lm = sum(y[i] for i in L)/len(L); rm = sum(y[i] for i in R)/len(R)
                gain = sse - (sum((y[i]-lm)**2 for i in L) + sum((y[i]-rm)**2 for i in R))
                if best is None or gain > best[0]: best = (gain, f, thr, L, R)
        if best is None or best[0] <= 1e-9: return _Node(sum(y)/len(y))
        _, f, thr, L, R = best
        self.importance[f] += best[0]
        n = _Node(0.0); n.f, n.thr = f, thr
        n.left = self._build([X[i] for i in L], [y[i] for i in L], depth+1)
        n.right = self._build([X[i] for i in R], [y[i] for i in R], depth+1)
        return n
    def _ptree(self, node, x):
        while node.f is not None:
            v = x[node.f]
            node = node.left if (not math.isnan(v) and v <= node.thr) else node.right
        return node.val
    def predict(self, row):
        x = self._vecspec(row, self.feat, self._cats)
        p = self.base
        for t in self.trees: p += self.lr * self._ptree(t, x)
        return p
    def feature_importance(self):
        names = [n for n, _ in self.feat]
        total = sum(self.importance.values()) or 1.0
        return {names[f]: self.importance.get(f, 0)/total for f in range(len(names))}
