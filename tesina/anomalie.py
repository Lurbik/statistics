"""Online anomaly detection on simulated network traffic.

Sections 3, 4 and 6 of the report. Every experiment is reproducible (fixed seeds).

Model of the traffic (packets per second, one value per second):
    lambda(t) = 1000 * (1 + 0.3 * sin(2 pi t / 7200))      slow daily-like drift, period 2 h
    x_t ~ Poisson(lambda(t) * G_t),  G_t ~ Gamma(mean 1, cv 0.05)   overdispersed counts

Detector (one pass, O(1) memory per stream):
    warm-up: Welford mean and variance on the first W seconds, no alarms
    then, for each new x:
        z = (x - m) / sqrt(v)                       score computed BEFORE the update
        alarm if z > h                              one-sided: floods only
        if no alarm: update the exponentially weighted mean and variance (Finch, 2009)
            d = x - m;  m = m + alpha*d;  v = (1 - alpha) * (v + alpha*d*d)
    Updates are frozen during an alarm so that the attack is not learnt as normal traffic.

All runs are vectorised over R independent replications (numpy arrays of length R).
"""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE, AMP, PERIOD, CV = 1000.0, 0.3, 7200.0, 0.05
T = 3 * 3600          # 3 hours of traffic, one sample per second
W = 300               # warm-up seconds
RESULTS = {}


def lam(t):
    return BASE * (1 + AMP * np.sin(2 * np.pi * t / PERIOD))


def traffic(rng, R, mult=None):
    """R series of T seconds. mult(t) -> array (R,) multiplies the rate (attacks)."""
    k = 1 / CV ** 2
    X = np.empty((T, R))
    for t in range(T):
        rate = lam(t) * rng.gamma(k, 1 / k, R)
        if mult is not None:
            rate = rate * mult(t)
        X[t] = rng.poisson(rate)
    return X


def warmup(X):
    """Welford on the first W samples of every series."""
    R = X.shape[1]
    n, m, S = 0, np.zeros(R), np.zeros(R)
    for x in X[:W]:
        n += 1
        d = x - m
        m += d / n
        S += d * (x - m)
    return m, S / (n - 1)


def detect(X, alpha, h, freeze=True, static=False):
    """Run the detector on every column of X. Returns the alarm matrix (T, R) and the baseline m."""
    m, v = warmup(X)
    alarms = np.zeros(X.shape, dtype=bool)
    base = np.zeros(X.shape)
    sd = np.zeros(X.shape)
    for t in range(W, X.shape[0]):
        x = X[t]
        z = (x - m) / np.sqrt(v)
        a = z > h
        alarms[t] = a
        base[t] = m
        sd[t] = np.sqrt(v)
        if static:
            continue
        upd = ~a if freeze else np.ones_like(a)
        d = x - m
        m = np.where(upd, m + alpha * d, m)
        v = np.where(upd, (1 - alpha) * (v + alpha * d * d), v)
    detect.last_sd = sd
    return alarms, base


def false_alarms_per_hour(alarms):
    """Alarm EPISODES (a run of consecutive alarm seconds counts once) per hour, per series."""
    a = alarms[W:]
    starts = a[1:] & ~a[:-1]
    eps = starts.sum(0) + a[0]
    return eps / ((a.shape[0]) / 3600)


# ---------------------------------------------------------------- Section 3: drift, static vs EWMA
def section3():
    rng = np.random.default_rng(3)
    R = 50
    X = traffic(rng, R)
    rows = []
    curves = {}
    for label, alpha, static in [("static (Welford, frozen)", 0.0, True), ("EWMA alpha=0.001", 0.001, False),
                                 ("EWMA alpha=0.01", 0.01, False), ("EWMA alpha=0.1", 0.1, False)]:
        al, b = detect(X, alpha, 4.0, static=static)
        fa = false_alarms_per_hour(al)
        track = np.sqrt(np.mean((b[W:] - lam(np.arange(W, T))[:, None]) ** 2))
        lt = lam(np.arange(W, T))[:, None]
        true_sd = np.sqrt(lt + (CV * lt) ** 2)
        sd_ratio = float(np.mean(detect.last_sd[W:] / true_sd))
        rows.append({"detector": label, "alpha": alpha, "memory_s": (None if static else round(1 / alpha)),
                     "half_life_s": (None if static else round(np.log(2) / alpha, 1)),
                     "false_alarms_per_hour": float(fa.mean()), "tracking_rmse_pps": float(track), "sd_estimate_over_true_sd": sd_ratio})
        curves[label] = b[:, 0]
    RESULTS["section3"] = rows
    t = np.arange(T) / 60
    plt.figure(figsize=(8, 4.2))
    plt.plot(t, X[:, 0], color="#c9d3d6", lw=0.6, label="traffic x_t (one series)")
    plt.plot(t, lam(np.arange(T)), "k--", lw=1, label="true rate")
    for lab, c in zip(curves, ["#b13d4a", "#7353a8", "#147d71", "#ae7016"]):
        plt.plot(t[W:], curves[lab][W:], color=c, lw=1.6, label=lab)
    plt.xlabel("minutes")
    plt.ylabel("packets per second")
    plt.title("Baselines on drifting traffic (no attack)")
    plt.legend(fontsize=8, ncol=2)
    plt.tight_layout()
    plt.savefig("fig/s3_baselines.png", dpi=200)
    plt.close()


# ---------------------------------------------------------------- Section 4: detection with attacks
def run_attacks(alpha, h, factor, R, seed, dur=600):
    rng = np.random.default_rng(seed)
    start = rng.integers(3600, T - dur - 60, R)          # attack starts at a random time after 1 h
    mult = lambda t: np.where((t >= start) & (t < start + dur), factor, 1.0)
    X = traffic(rng, R, mult)
    al, _ = detect(X, alpha, h)
    idx = np.arange(T)[:, None]
    inside = (idx >= start) & (idx < start + dur)
    first = np.where(np.any(al & inside, 0), np.argmax(al & inside, 0) - start, np.nan)
    outside = al & ~inside & (idx >= W)
    starts = outside[1:] & ~outside[:-1]
    fa = (starts.sum(0) + outside[0]) / ((T - W - dur) / 3600)
    return {"detected": float(np.mean(~np.isnan(first))),
            "delay_s": float(np.nanmean(first)) if np.any(~np.isnan(first)) else None,
            "false_alarms_per_hour": float(fa.mean()),
            "alarm_seconds_outside_attack_frac": float(outside[W:].mean())}


def section4():
    rows = []
    R = 100
    for factor in [1.2, 1.5, 2.0]:
        for h in [3.0, 4.0, 5.0, 6.0]:
            r = run_attacks(0.01, h, factor, R, seed=int(10 * factor + h))
            rows.append({"factor": factor, "h": h, "alpha": 0.01, **r})
    for alpha in [0.003, 0.03]:
        r = run_attacks(alpha, 4.0, 1.2, R, seed=int(1000 * alpha))
        rows.append({"factor": 1.2, "h": 4.0, "alpha": alpha, **r})
    RESULTS["section4"] = rows
    # figure: detection vs h (left), false alarms vs h (right, log scale)
    hs = [3.0, 4.0, 5.0, 6.0]
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
    for f, c in zip([1.2, 1.5, 2.0], ["#ae7016", "#147d71", "#7353a8"]):
        sub = [r for r in rows if r["factor"] == f and r["alpha"] == 0.01]
        ax[0].plot(hs, [r["detected"] * 100 for r in sub], "o-", color=c, label=f"attack x{f}")
    ax[0].set_xlabel("threshold h"); ax[0].set_ylabel("% of attacks detected"); ax[0].set_ylim(0, 105)
    ax[0].legend(fontsize=8)
    fa = [np.mean([r["false_alarms_per_hour"] for r in rows if r["h"] == h and r["alpha"] == 0.01]) for h in hs]
    hours = R * (T - W - 600) / 3600                       # observed hours per point (outside attacks)
    ok = [(h, v) for h, v in zip(hs, fa) if v > 0]
    ax[1].plot([h for h, _ in ok], [v for _, v in ok], "ko-", label="observed")
    for h, v in ok:
        ax[1].annotate(f"{v:.2g}", (h, v), textcoords="offset points", xytext=(8, 4), fontsize=8)
    for h, v in zip(hs, fa):
        if v == 0:   # nothing observed: plot the 95% upper bound from the rule of three, 3/hours
            ax[1].plot([h], [3 / hours], "kv", mfc="white", label="none observed: 95% upper bound")
            ax[1].annotate(f"< {3 / hours:.2g}", (h, 3 / hours), textcoords="offset points", xytext=(-6, 8), ha="right", fontsize=8)
    ax[1].set_yscale("log"); ax[1].set_ylim(3e-3, 40); ax[1].set_xlim(2.7, 6.3)
    ax[1].set_xlabel("threshold h"); ax[1].set_ylabel("false alarms per hour (log)"); ax[1].legend(fontsize=8)
    fig.suptitle("EWMA z-score detector, alpha = 0.01, 10-minute attacks (100 runs per point)")
    fig.tight_layout()
    fig.savefig("fig/s4_detection.png", dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------- Section 4b: how reliable is the baseline
def section4b():
    """Spread of the EWMA mean around the true rate vs the theory sigma*sqrt(alpha/(2-alpha))."""
    rng = np.random.default_rng(44)
    R = 200
    out = []
    for alpha in [0.001, 0.01, 0.1]:
        # stationary traffic (no drift) so that the only error is the random one
        k = 1 / CV ** 2
        X = np.empty((4000, R))
        for t in range(4000):
            X[t] = rng.poisson(BASE * rng.gamma(k, 1 / k, R))
        m = X[:W].mean(0)
        for x in X[W:]:
            m = m + alpha * (x - m)
        sigma = float(X[W:].std())
        out.append({"alpha": alpha, "n_eff": round((2 - alpha) / alpha, 1), "sd_baseline_sim": float(m.std()),
                    "sd_theory": sigma * np.sqrt(alpha / (2 - alpha)), "sigma": sigma})
    RESULTS["section4b"] = out


# ---------------------------------------------------------------- Section 6: poisoning the baseline
def reference_profile():
    """Average traffic per 5-minute slot on one clean previous day (one series, its own seed)."""
    x = traffic(np.random.default_rng(999), 1)[:, 0]
    slots = x[: T - T % 300].reshape(-1, 300).mean(1)
    return np.repeat(slots, 300)[:T] if len(slots) * 300 >= T else np.concatenate([np.repeat(slots, 300), np.full(T - len(slots) * 300, slots[-1])])


def ramp_run(alpha, h, slope, R, seed, guard=False, dur=3600):
    """Traffic grows by `slope` (fraction of BASE per second) for `dur` seconds after t0 = 1 h.
    guard=True adds a check the attacker cannot move: the EWMA baseline is compared with a reference
    profile measured on a previous clean day (5-minute averages); alarm when it exceeds it by more than 25 %."""
    rng = np.random.default_rng(seed)
    t0 = 3600
    mult = lambda t: 1.0 + slope * np.clip(t - t0, 0, dur)
    X = traffic(rng, R, mult)
    al, b = detect(X, alpha, h)
    ts = np.arange(T)
    win = (ts >= t0) & (ts < t0 + dur)
    caught = al[win].any(0)
    first_z = np.where(caught, np.argmax(al[win], 0), np.nan)
    res = {"slope_per_s": slope, "final_multiplier": 1 + slope * dur,
           "caught_by_zscore": float(caught.mean()),
           "delay_zscore_s": float(np.nanmean(first_z)) if caught.any() else None}
    if guard:
        ref = reference_profile()[:, None]
        g = (b / ref > 1.25) & win[:, None]
        cg = g.any(0)
        res["caught_by_guard"] = float(cg.mean())
        res["delay_guard_s"] = float(np.nanmean(np.where(cg, np.argmax(g, 0) - t0, np.nan))) if cg.any() else None
        res["guard_false_alarm_before_ramp"] = float(((b / ref > 1.25) & ((ts >= W) & (ts < t0))[:, None]).any(0).mean())
    return res, X[:, 0], b[:, 0], al[:, 0]


def section6():
    rows = []
    R = 50
    for slope in [0.0, 0.00005, 0.0002, 0.001, 0.005]:
        r, *_ = ramp_run(0.01, 4.0, slope, R, seed=int(slope * 1e6), guard=True)
        rows.append(r)
    RESULTS["section6"] = rows
    # theory: lag of an EWMA behind a linear ramp of slope s (pps per second) is s*(1-alpha)/alpha
    sigma = np.sqrt(BASE + (BASE * CV) ** 2)
    RESULTS["section6_theory"] = {"sigma_pps_at_base": float(sigma),
                                  "max_undetected_slope_pps_per_s": float(4.0 * 0.01 * sigma / (1 - 0.01)),
                                  "as_fraction_of_base_per_s": float(4.0 * 0.01 * sigma / (1 - 0.01) / BASE)}
    _, x, b, a = ramp_run(0.01, 4.0, 0.0002, 1, seed=7)
    t = np.arange(T) / 60
    plt.figure(figsize=(8, 4.2))
    plt.plot(t, x, color="#c9d3d6", lw=0.6, label="traffic with slow ramp (+0.02 % of base per second)")
    plt.plot(t, lam(np.arange(T)), "k--", lw=1, label="normal profile")
    plt.plot(t[W:], b[W:], color="#147d71", lw=1.6, label="EWMA baseline (alpha = 0.01)")
    plt.plot(t, 1.25 * reference_profile(), color="#b13d4a", lw=1, ls=":", label="guard: 1.25 x previous-day profile")
    if a.any():
        plt.plot(t[a], x[a], "r.", ms=3, label="z-score alarms")
    plt.axvline(60, color="grey", lw=0.8)
    plt.xlabel("minutes"); plt.ylabel("packets per second")
    plt.title("Baseline poisoning: the detector learns the attack")
    plt.legend(fontsize=8); plt.tight_layout()
    plt.savefig("fig/s6_poisoning.png", dpi=200)
    plt.close()


if __name__ == "__main__":
    section3(); print("section 3 done")
    section4b(); print("section 4b done")
    section4(); print("section 4 done")
    section6(); print("section 6 done")
    with open("results_anomalie.json", "w") as f:
        json.dump(RESULTS, f, indent=1)
    print(json.dumps(RESULTS, indent=1))
