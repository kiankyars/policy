"""One version of the estimate, prepared once so that it can be refitted for any assignment of wins and losses in a fraction of a millisecond.

A scramble flips the sign of all margins of one government on one day. Distances from the line do not change, so the window, the weights and
the covariates stay the same; only the side of each vote changes.
"""
import numpy as np


class Version:
    def __init__(self, s, y, covs=(), h=9.0, degree=1, cluster="gov", kernel="tri", clip=None, mask=None, weights="day", doughnut=0.0, minimum=30, b=None):
        """s: dict of full-length arrays (margin a = |margin|, day code, gov code, county code, columns). clip: percent pulled in at each end."""
        self.ok = False
        a = s["a"]
        use = np.isfinite(s[y]) & (a <= 30)
        for c in covs:
            use &= np.isfinite(s[c])
        if mask is not None:
            use &= mask
        use &= a >= doughnut
        i = np.flatnonzero(use)
        if len(i) < 80:
            return
        yy = s[y][i]
        if clip:
            lo, hi = np.percentile(yy, [clip, 100 - clip])        # limits from all votes of this sample within 30 points, whoever won
            yy = np.clip(yy, lo, hi)
        _, inv, n = np.unique(s["day"][i], return_inverse=True, return_counts=True)
        w = 1.0 / n[inv] if weights == "day" else np.ones(len(i))
        if weights not in ("day", "one"):
            w = w * 0 + (1.0 / n[inv]) * s[weights][i]
        wide = max(h, b or 0)
        inside = a[i] < wide
        self.i = i = i[inside]
        self.y, w, m = yy[inside], w[inside], a[i] / h
        self.robust = b is not None
        self.k = w * ((1 - m).clip(0) if kernel == "tri" else (1 - m ** 2).clip(0) if kernel == "epa" else (m < 1).astype(float))
        self.day = s["day"][i]
        self.cl = np.unique(s["gov" if cluster == "gov" else "county"][i], return_inverse=True)[1]
        self.g = self.cl.max() + 1 if len(i) else 0
        self.p = degree + 1
        self.B = np.column_stack([m ** j for j in range(self.p)])                 # 1, m, m^2 ...
        self.q = len(covs)
        if self.q:
            z = np.column_stack([s[c][i] for c in covs])
            self.Z = z - np.average(z, axis=0, weights=self.k)
            KZ = self.Z * self.k[:, None]
            self.ZZ, self.Zy = KZ.T @ self.Z, KZ.T @ self.y
        KB = self.B * self.k[:, None]
        iu = [(a_, b_) for a_ in range(self.p) for b_ in range(a_, self.p)]
        cols = [KB[:, a_] * self.B[:, b_] for a_, b_ in iu] + [KB[:, a_] * self.y for a_ in range(self.p)]
        if self.q:
            cols += [KB[:, a_] * self.Z[:, c] for a_ in range(self.p) for c in range(self.q)]
        self.M, self.iu = np.column_stack(cols), iu
        self.total = self.M.sum(0)
        self.n = len(i)
        self.minimum = minimum
        if self.robust:
            mb = a[i] / b
            self.kb = w * (1 - mb).clip(0)
            C = np.column_stack([m ** j for j in range(3)])
            self.C = C
            KC = C * self.kb[:, None]
            self.iq = [(a_, b_) for a_ in range(3) for b_ in range(a_, 3)]
            z = self.Z if self.q else np.zeros((self.n, 0))
            self.Mb = np.column_stack([KC[:, a_] * C[:, b_] for a_, b_ in self.iq] + [KC[:, a_] * self.y for a_ in range(3)]
                                      + [KC[:, a_] * z[:, c] for a_ in range(3) for c in range(self.q)] + [self.k * m ** 2, self.k * m ** 3])
            self.totalb = self.Mb.sum(0)
        self.ok = True

    def sides(self, yes):
        in_h = self.k > 0
        return int((in_h & (yes == 0)).sum()), int((in_h & (yes > 0)).sum())

    def fit(self, yes):
        """yes: 0/1 for every vote of the full sample. Returns the jump and its clustered error."""
        d = yes[self.i]
        on = d @ self.M
        off = self.total - on
        p, q, f = self.p, self.q, len(self.iu)
        A = np.zeros((2 * p + q, 2 * p + q))
        r = np.zeros(2 * p + q)
        for t, side in ((0, on), (p, off)):
            for v, (a, b) in zip(side[:f], self.iu):
                A[t + a, t + b] = A[t + b, t + a] = v
            r[t:t + p] = side[f:f + p]
            if q:
                c = side[f + p:].reshape(p, q)
                A[t:t + p, 2 * p:] = c
                A[2 * p:, t:t + p] = c.T
        if q:
            A[2 * p:, 2 * p:] = self.ZZ
            r[2 * p:] = self.Zy
        try:
            I = np.linalg.inv(A)
        except np.linalg.LinAlgError:
            return np.nan, np.nan
        beta = I @ r
        if self.robust:
            return self._robust(d, beta[2 * p:])
        row = I[0] - I[p]
        w_on, w_off, b_on, b_off = row[:p], row[p:2 * p], beta[:p], beta[p:2 * p]
        fit_on, fit_off = self.B @ np.column_stack([b_on, w_on]), self.B @ np.column_stack([b_off, w_off])
        e = self.y - np.where(d > 0, fit_on[:, 0], fit_off[:, 0])
        g = np.where(d > 0, fit_on[:, 1], fit_off[:, 1])
        if q:
            e = e - self.Z @ beta[2 * p:]
            g = g + self.Z @ row[2 * p:]
        s = np.bincount(self.cl, self.k * g * e, minlength=self.g)
        v = (s ** 2).sum() * self.g / (self.g - 1) * (self.n - 1) / (self.n - 2 * p - q)
        return beta[0] - beta[p], np.sqrt(v)

    def _robust(self, d, gamma):
        """Bias-corrected estimate with its robust error (Calonico, Cattaneo, Titiunik), window h for the line and b for the curve. Returns
        that estimate, not the plain one, since the interval is centered on it."""
        on = d @ self.M
        onb = d @ self.Mb
        out, share = 0.0, np.zeros(self.n)
        p, f, fq, q = self.p, len(self.iu), len(self.iq), self.q
        for sgn, S, Sb, on_side in ((1, on, onb, d > 0), (-1, self.total - on, self.totalb - onb, d <= 0)):
            G, H = np.zeros((p, p)), np.zeros((3, 3))
            for v, (a, b) in zip(S[:f], self.iu):
                G[a, b] = G[b, a] = v
            for v, (a, b) in zip(Sb[:fq], self.iq):
                H[a, b] = H[b, a] = v
            ry, rb = S[f:f + p].copy(), Sb[fq:fq + 3].copy()
            if q:
                ry -= S[f + p:].reshape(p, q) @ gamma
                rb -= Sb[fq + 3:fq + 3 + 3 * q].reshape(3, q) @ gamma
            Gi, Hi = np.linalg.inv(G), np.linalg.inv(H)
            curve = Hi @ rb
            lead = Gi[0] @ Sb[-2:]
            out += sgn * (Gi[0] @ ry - lead * curve[2])
            lin = self.k * (self.B @ Gi[0]) - lead * self.kb * (self.C @ Hi[2])
            res = self.y - (self.Z @ gamma if q else 0) - self.C @ curve
            share += np.where(on_side, sgn * lin * res, 0.0)
        s = np.bincount(self.cl, share, minlength=self.g)
        v = (s ** 2).sum() * self.g / (self.g - 1) * (self.n - 1) / (self.n - 6 - q)
        return out, np.sqrt(v)


def arrays(s, columns):
    """The sample as a dict of arrays, with codes for government, county and government-day."""
    import pandas as pd
    d = {c: np.array(s[c], dtype=float, copy=True) for c in columns}
    for c in d:
        d[c][~np.isfinite(d[c])] = np.nan
    m = s["margin"].to_numpy(float)
    d["a"], d["yes"] = np.abs(m), (m >= 0).astype(float)
    d["gov"], d["county"] = pd.factorize(s["gov_id"])[0], pd.factorize(s["county_code"])[0]
    d["day"] = s.groupby(["gov_id", "date"]).ngroup().to_numpy()
    d["county_day"] = s.groupby(["county_code", "date"]).ngroup().to_numpy()
    return d


def scrambled(yes, group, rng):
    """Flip the result of every vote of a group (a government on a day) together, by a fair coin."""
    flip = rng.integers(0, 2, group.max() + 1)[group]
    return np.where(flip == 1, 1 - yes, yes)
