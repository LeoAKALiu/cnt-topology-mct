"""A06: weak-link removal (thesis §5.2.2(4), Eq.5.22-5.24; T04 R19-R21). f approved by the user 2026-11-11.

    python -P -m cnt.weak --selftest
The thesis lists the inputs of the reliability score f but not its form (R20) nor the smoothing window (R19); everything
below is our definition; theta_rel = 0.4 (R21) belongs to the thesis' unknown f, so it is re-chosen on tune
(scripts/m3_tune_a06.py, 0.4 in the grid). Each term is in [0, 1] and has no free parameter:
  s_peak  PeakSig: departure series of the exit node (tracklet ends, 1 s bins) and arrival series of the entry node
          (tracklet starts), each summed over a +-W_S window (Eq.5.23), cross-correlated over lags 0..max gap (from the window's lower end if it is negative, v7 signed edges) and summed
          over the history scenes; s_peak = (max C inside the edge's time window mu +- k*sigma - median C) / max C, clipped.
  s_n     |D|: 1 - tau_freq / |D| (an edge already has |D| > tau_freq; 6 -> 0.17, 10 -> 0.5, 20 -> 0.75)
  s_cv    sigma / mu: 1 / (1 + sigma / mu) (sigma = mu -> 0.5)
  s_shape DistributionShape: share of the KDE mass in the basin of the highest mode (unimodal -> 1)
f = mean of the four; an edge is removed if f < theta_rel. Uses no gid.
"""
import sys

import numpy as np

W_S = 2   # R19 smoothing half-window in seconds: our choice


def _smooth(x):
    return np.convolve(x, np.ones(2 * W_S + 1), 'same')


def peak_sig(scenes, a, b, e, fps, max_lag_s):
    """scenes: labelled tracklets per history scene (cam set already applied); a/b: exit / entry node; e: cnt.assoc.Edge."""
    # no gap bound (max_lag_s inf, v7 cams11) -> every lag inside the longest scene; finite bounds (60/120 s) are shorter
    L = int(np.ceil(min(max_lag_s, max(max(t.f_end.max(), t.f_start.max()) for t in scenes) / fps)))
    K0 = min(0, int(np.floor(e.lo)))   # signed edge (v7 overlap): negative lags = arrival before departure; else 0
    C = np.zeros(L + 1 - K0)
    for t in scenes:
        n = int(max(t.f_end.max(), t.f_start.max()) // fps) + L + 2
        dep = _smooth(np.bincount((t.f_end[t.n_end == a] // fps).astype(int), minlength=n)[:n])
        arr = _smooth(np.bincount((t.f_start[t.n_start == b] // fps).astype(int), minlength=n)[:n])
        C += [dep[:n - k] @ arr[k:] if k >= 0 else dep[-k:] @ arr[:n + k] for k in range(K0, L + 1)]
    if C.max() <= 0:
        return 0.0
    inside = C[max(0, int(np.floor(e.lo)) - K0):max(0, int(np.ceil(e.hi)) - K0 + 1)]
    return float(np.clip(((inside.max() if len(inside) else 0) - np.median(C)) / C.max(), 0, 1))


def shape(e):
    if e.kde is None:
        return 1.0
    sd = e.dt.std()
    g = np.linspace(e.dt.min() - 3 * sd, e.dt.max() + 3 * sd, 512)
    d = e.kde(g)
    i = lo = hi = int(d.argmax())
    while lo > 0 and d[lo - 1] <= d[lo]:
        lo -= 1
    while hi < len(d) - 1 and d[hi + 1] <= d[hi]:
        hi += 1
    return float(d[lo:hi + 1].sum() / d.sum())


def reliability(topo, scenes, fps, tau_freq, max_lag_s):
    """-> {edge: {'f', 's_peak', 's_n', 's_cv', 's_shape'}}"""
    out = {}
    for (a, b), e in topo.items():
        mu, sd = e.dt.mean(), e.dt.std()
        s = {'s_peak': peak_sig(scenes, a, b, e, fps, max_lag_s), 's_n': 1 - tau_freq / len(e.dt),
             's_cv': 1 / (1 + sd / mu) if mu > 0 else 0.0, 's_shape': shape(e)}
        out[(a, b)] = {'f': float(np.mean(list(s.values()))), **s}
    return out


def prune(topo, rel, theta):
    return {k: e for k, e in topo.items() if rel[k]['f'] >= theta}


def selftest():
    import pandas as pd
    from cnt.assoc import Edge
    fps = 10
    # node x#0 -> y#0: 20 people leave x and arrive at y 5 s later; z#0 arrivals are unrelated (fixed random times)
    rng = np.random.default_rng(0)
    ends = np.arange(20) * 150 + 100
    t = pd.DataFrame({'f_end': np.r_[ends, ends + 50, rng.integers(0, 3000, 20)],
                      'f_start': np.r_[ends - 50, ends + 50, rng.integers(0, 3000, 20)],
                      'n_end': ['x#0'] * 20 + ['y#1'] * 20 + ['z#1'] * 20, 'n_start': ['x#1'] * 20 + ['y#0'] * 20 + ['z#0'] * 20})
    good, bad = Edge(np.full(20, 5.0) + rng.normal(0, .3, 20), 2), Edge(np.r_[np.full(10, 3.0), np.full(10, 40.0)] + rng.normal(0, .3, 20), 2)
    sp = peak_sig([t], 'x#0', 'y#0', good, fps, 60)
    assert sp > 0.5 and peak_sig([t], 'x#0', 'z#0', good, fps, 60) < sp, sp
    assert shape(good) > 0.95 and 0.4 < shape(bad) < 0.6
    rel = reliability({('x#0', 'y#0'): good, ('x#0', 'z#0'): bad}, [t], fps, 5, 60)
    # averaging is lenient: the bimodal, uncorrelated edge still clears 0.4 because 20 samples give s_n = 0.75
    assert rel[('x#0', 'y#0')]['f'] > 0.85 and 0.4 < rel[('x#0', 'z#0')]['f'] < 0.6, rel
    assert list(prune({('x#0', 'y#0'): good, ('x#0', 'z#0'): bad}, rel, 0.6)) == [('x#0', 'y#0')]
    # signed edge: x#0 departures are followed by y#1 arrivals 5 s EARLIER (overlap); lags below 0 are now searched
    so = Edge(np.full(20, -5.0) + rng.normal(0, .3, 20), 2)
    t2 = t.assign(f_start=np.r_[ends - 50, ends - 50, rng.integers(0, 3000, 20)], n_start=['x#1'] * 20 + ['y#1'] * 20 + ['z#0'] * 20)
    assert so.signed and peak_sig([t2], 'x#0', 'y#1', so, fps, 60) > 0.5
    assert peak_sig([t], 'x#0', 'y#0', good, fps, np.inf) > 0.5   # unbounded gap: lags up to the scene length (305 s)
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
