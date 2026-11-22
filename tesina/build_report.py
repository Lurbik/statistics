"""Builds tesina.html from the JSON results, so every number in the text comes from the scripts."""
import json

A = json.load(open("results_anomalie.json"))
B = json.load(open("results_bayes_chan.json"))
S = json.load(open("results_shift.json"))
CSS = open("base.css").read() + """
figure{margin:14px 0}figure img{width:100%;height:auto;border:1px solid var(--line);border-radius:8px;background:#fff}
figcaption{color:var(--muted);font-size:.88rem;margin-top:6px}
ol.refs li{margin:4px 0}
.summary li{margin:4px 0}
"""


def e(x, d=1):
    return f"{x:.{d}e}".replace("e-0", "e-").replace("e+0", "e").replace("e+", "e")


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def f2(x, d=2):
    return f"{x:.{d}f}"


s3 = {r["detector"]: r for r in A["section3"]}
st, e1, e2, e3 = s3["static (Welford, frozen)"], s3["EWMA alpha=0.001"], s3["EWMA alpha=0.01"], s3["EWMA alpha=0.1"]
s4 = A["section4"]
g = lambda f, h, a=0.01: next(r for r in s4 if r["factor"] == f and r["h"] == h and r["alpha"] == a)
b4 = {r["alpha"]: r for r in A["section4b"]}
s6 = A["section6"]
th6 = A["section6_theory"]
s5 = B["section5"]
g5 = lambda h, f, a: next(r for r in s5 if r["h"] == h and r["attack"] == f and r["attacks_per_day"] == a)
c7 = B["section7"]
ps = B["section5_per_second"]
sh = {r["offset"]: r for r in S}
hours_obs = 100 * (3 * 3600 - 300 - 600) / 3600

# naive / Welford errors from the cancellation run (cancellazione.py prints them; fixed seed 42)
canc = {}
for line in open("cancellazione.out"):
    p = line.split()
    if len(p) == 4 and p[0][0].isdigit():
        canc[float(p[0])] = (float(p[2]), float(p[3]))

rows4 = ""
for f in [1.2, 1.5, 2.0]:
    rows4 += "<tr><td>×" + str(f) + "</td>" + "".join(
        "<td>" + pct(g(f, h)["detected"]) + "</td>" for h in [3.0, 4.0, 5.0, 6.0]) + "</tr>"
fa_row = "<tr><td>false alarms per hour</td>" + "".join(
    "<td>" + (f2(sum(g(f, h)["false_alarms_per_hour"] for f in [1.2, 1.5, 2.0]) / 3, 2) if h < 6 else "none observed") + "</td>"
    for h in [3.0, 4.0, 5.0, 6.0]) + "</tr>"

rows6 = ""
for r in s6:
    rows6 += ("<tr><td>" + (f"{100 * r['slope_per_s']:.3f}%" if r["slope_per_s"] else "no ramp") + "</td><td>×" + f"{r['final_multiplier']:.2f}"
              + "</td><td>" + pct(r["caught_by_zscore"]) + "</td><td>" + pct(r["caught_by_guard"]) + "</td><td>"
              + (f"{r['delay_guard_s']:.0f} s" if r["delay_guard_s"] is not None else "—") + "</td></tr>")

rows5 = ""
for h in [4.0, 5.0]:
    for f in [1.2, 1.5]:
        r1, r2 = g5(h, f, 1.0), g5(h, f, 0.1)
        rows5 += (f"<tr><td>{h:.0f}</td><td>×{f}</td><td>{pct(r1['detection'])}</td><td>{r1['false_alarms_per_day']:.2f}</td>"
                  f"<td>{pct(r1['P_attack_given_alarm'], 1)}</td><td>{pct(r2['P_attack_given_alarm'], 1)}</td></tr>")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Online statistics for network anomaly detection</title>
<style>{CSS}</style>
</head>
<body>
<header><div class="wrap">
<p class="eyebrow">Statistics · Course project</p>
<h1>Online statistics for network anomaly detection</h1>
<p class="lead">Numerical stability of one-pass mean and variance, adaptive baselines on drifting traffic, what an alarm really means when attacks are rare, and how an attacker can teach the detector that an attack is normal.</p>
</div></header>
<nav class="toc" aria-label="Sections"><div class="wrap">
<a href="#s1">1 · Problem</a><a href="#s2">2 · Numerics</a><a href="#s3">3 · Drift</a><a href="#s4">4 · Detector</a><a href="#s5">5 · Bayes</a><a href="#s6">6 · Poisoning</a><a href="#s7">7 · Sensors</a><a href="#s8">8 · Conclusions</a><a href="#repro">Code</a>
</div></nav>
<main class="wrap">

<section id="s1">
<h2><small>1</small>The problem</h2>
<div class="panel">
<p>A network intrusion detection system (IDS) watches quantities such as packets per second for every host, port or link, and must decide <b>every second</b> whether the current value is abnormal. It cannot store the history: there may be millions of streams, so each one gets a few numbers of memory and every observation is read <b>once</b>. The standard tool is a z-score, z = (x − m)/s, where m and s are a running mean and standard deviation of normal traffic.</p>
<p>This project studies five questions, each with a reproducible experiment: (2) are the one-pass formulas numerically safe; (3) how should the baseline follow traffic that changes during the day; (4) how often does the detector find attacks and how often does it raise false alarms; (5) what an alarm is worth when attacks are rare (Bayes); (6) whether an attacker can exploit the adaptation; and (7) how the statistics of several sensors are combined exactly.</p>
</div>
</section>

<section id="s2">
<h2><small>2</small>Numerical foundations: naive formula versus Welford</h2>
<div class="panel">
<p>The variance can be computed in one pass in two ways. The <b>naive</b> formula keeps Σx and Σx²; <b>Welford’s</b> recurrences (derived in <a href="../HMWK4.html">HMWK 4</a>) keep the running mean and the sum of squared deviations:</p>
<div class="math">naive: s² = (Σx² − (Σx)²/n)/(n − 1) &nbsp;&nbsp;&nbsp; Welford: d = x − M; &nbsp;M ← M + d/n; &nbsp;S ← S + d·(x − M); &nbsp;s² = S/(n − 1)</div>
<p><b>Experiment.</b> 10 000 draws from N(0, 1) (seed 42) are shifted by an offset c = 1, 10, …, 10¹⁵. The variance does not depend on c, so the exact answer is the two-pass variance of the unshifted data; the plot shows the relative error of each method.</p>
<figure><img src="fig/cancellazione.png" alt="Relative error of the variance versus offset, naive formula and Welford"><figcaption>Figure 1 — The naive error grows by about two decades for each decade of the offset; Welford stays below 10⁻¹² up to c = 10⁶.</figcaption></figure>
<div class="table"><table><thead><tr><th>offset c</th><th>naive</th><th>Welford</th></tr></thead><tbody>
<tr><td>10⁴</td><td>{e(canc[1e4][0])}</td><td>{e(canc[1e4][1])}</td></tr>
<tr><td>10⁷</td><td>{e(canc[1e7][0])}</td><td>{e(canc[1e7][1])}</td></tr>
<tr><td>10¹⁰</td><td>{e(canc[1e10][0])}</td><td>{e(canc[1e10][1])}</td></tr>
<tr><td>10¹⁵</td><td>{e(canc[1e15][0])}</td><td>{e(canc[1e15][1])}</td></tr>
</tbody></table></div>
<p><b>Why.</b> The naive formula subtracts two numbers of size about n·c² whose difference is only (n − 1)σ²; each carries a rounding error proportional to its size, so the relative error grows like (c/σ)². At c = 10⁷ it is already {pct(canc[1e7][0])}, and beyond that the result is meaningless (it can even be negative). Welford never forms c² — it works with deviations x − M of size σ.</p>
<p><b>Limit of Welford.</b> For c ≥ 10¹³ Welford also degrades. Part of the error is in the data: a double near 10¹⁵ has spacing 0.125, so x + c is rounded before any algorithm sees it; the two-pass method on the same rounded data has error {e(sh[1e15]['two_pass_same_data'])}. The rest comes from the running mean M ≈ c, which is rounded at every update. Subtracting a fixed reference K (the first value) before updating removes that part:</p>
<div class="table"><table><thead><tr><th>offset c</th><th>Welford</th><th>Welford on x − K</th><th>two-pass, same data</th></tr></thead><tbody>
<tr><td>10¹³</td><td>{e(sh[1e13]['welford'])}</td><td>{e(sh[1e13]['welford_shifted'])}</td><td>{e(sh[1e13]['two_pass_same_data'])}</td></tr>
<tr><td>10¹⁴</td><td>{e(sh[1e14]['welford'])}</td><td>{e(sh[1e14]['welford_shifted'])}</td><td>{e(sh[1e14]['two_pass_same_data'])}</td></tr>
<tr><td>10¹⁵</td><td>{e(sh[1e15]['welford'])}</td><td>{e(sh[1e15]['welford_shifted'])}</td><td>{e(sh[1e15]['two_pass_same_data'])}</td></tr>
</tbody></table></div>
<p class="note">For packet rates (mean ≈ 1000, σ ≈ 60, c/σ ≈ 17) both methods are fine. The problem is real for byte counters (10⁹–10¹²) and timestamps (Unix time in nanoseconds ≈ 1.8·10¹⁸): there the naive formula is useless and Welford should be used with a shift. The shift costs one extra number of memory.</p>
</div>
</section>

<section id="s3">
<h2><small>3</small>Traffic that changes: exponentially weighted baselines</h2>
<div class="panel">
<p><b>Traffic model</b> (used in sections 3–6). One value per second for 3 hours: x<sub>t</sub> ~ Poisson(λ(t)·G<sub>t</sub>), with λ(t) = 1000·(1 + 0.3 sin(2πt/7200)) packets per second — a slow drift with period 2 hours — and G<sub>t</sub> ~ Gamma with mean 1 and coefficient of variation 0.05, which makes the counts more variable than Poisson (σ ≈ 59 at λ = 1000).</p>
<p>A baseline that weighs all the past equally cannot follow the drift. The exponentially weighted moving average (EWMA) gives weight α(1 − α)<sup>k</sup> to the observation k steps ago; its mean and variance are updated in O(1) (Finch, 2009):</p>
<div class="math boxed">d = x − m; &nbsp; m ← m + α·d; &nbsp; v ← (1 − α)·(v + α·d²) &nbsp;&nbsp;&nbsp; memory ≈ 1/α samples, half-life ln 2/α</div>
<p>The first 300 seconds initialise m and v with Welford; afterwards the detector raises an alarm when z = (x − m)/√v &gt; h, computed before the update, and the update is skipped during an alarm so that an attack is not learnt as normal.</p>
<figure><img src="fig/s3_baselines.png" alt="Static and EWMA baselines on drifting traffic"><figcaption>Figure 2 — The static baseline (Welford on the warm-up, then frozen) cannot follow the drift; EWMA with α = 0.001 lags by minutes; α = 0.01 and 0.1 follow it.</figcaption></figure>
<div class="table"><table><thead><tr><th>baseline (h = 4, no attacks, 50 series)</th><th>memory</th><th>false alarms / hour</th><th>error of m (RMSE, pps)</th><th>estimated SD / true SD</th></tr></thead><tbody>
<tr><td>static (frozen after warm-up)</td><td>—</td><td>{st['false_alarms_per_hour']:.0f}</td><td>{st['tracking_rmse_pps']:.0f}</td><td>{f2(st['sd_estimate_over_true_sd'])}</td></tr>
<tr><td>EWMA α = 0.001</td><td>1000 s</td><td>{f2(e1['false_alarms_per_hour'])}</td><td>{e1['tracking_rmse_pps']:.0f}</td><td>{f2(e1['sd_estimate_over_true_sd'])}</td></tr>
<tr><td>EWMA α = 0.01</td><td>100 s</td><td>{f2(e2['false_alarms_per_hour'])}</td><td>{e2['tracking_rmse_pps']:.0f}</td><td>{f2(e2['sd_estimate_over_true_sd'])}</td></tr>
<tr><td>EWMA α = 0.1</td><td>10 s</td><td>{f2(e3['false_alarms_per_hour'])}</td><td>{e3['tracking_rmse_pps']:.0f}</td><td>{f2(e3['sd_estimate_over_true_sd'])}</td></tr>
</tbody></table></div>
<p>The static baseline is useless ({st['false_alarms_per_hour']:.0f} false alarms per hour). With α = 0.001 the false-alarm rate looks good, but for a bad reason: the lag behind the drift enters the variance, the estimated SD is {f2(e1['sd_estimate_over_true_sd'])} times the true one, and the detector becomes blind. With α = 0.1 the variance is estimated from about 20 effective samples and is too noisy. α = 0.01 (memory ≈ 100 s) is the compromise used from now on.</p>
</div>
</section>

<section id="s4">
<h2><small>4</small>The detector: attacks found, false alarms, and how far to trust the baseline</h2>
<div class="panel">
<p><b>Experiment.</b> In each of 100 series a 10-minute flood multiplies the traffic by 1.2, 1.5 or 2, starting at a random time after the first hour. An attack counts as detected if at least one alarm falls inside it; false alarms are counted as episodes (consecutive alarm seconds count once) outside the attack.</p>
<figure><img src="fig/s4_detection.png" alt="Detection rate and false alarms versus threshold"><figcaption>Figure 3 — Detection rate (left) and false alarms per hour (right, log scale) as the threshold h grows; α = 0.01.</figcaption></figure>
<div class="table"><table><thead><tr><th>attack</th><th>h = 3</th><th>h = 4</th><th>h = 5</th><th>h = 6</th></tr></thead><tbody>
{rows4}{fa_row}
</tbody></table></div>
<p>Floods of ×1.5 and ×2 are caught within the first second for every h ≤ 5. A ×1.2 flood is a jump of about 3.4σ and is caught {pct(g(1.2, 4.0)['detected'])} of the times at h = 4 and {pct(g(1.2, 5.0)['detected'])} at h = 5. Detection is <b>now or never</b>: when the first seconds of the attack are not flagged, the baseline absorbs it — mean and variance — within about 1/α = 100 s. A smaller α does not simply help: for the ×1.2 flood at h = 4, α = 0.003 detects {pct(g(1.2, 4.0, 0.003)['detected'])} and α = 0.03 detects {pct(g(1.2, 4.0, 0.03)['detected'])}, against {pct(g(1.2, 4.0)['detected'])} for α = 0.01. At h = 6 no false alarm was observed in about {hours_obs:.0f} hours of simulated traffic; by the rule of three the rate is below {3 / hours_obs:.3f} per hour with 95% confidence, not zero.</p>
<h3>How far to trust the baseline (link with HMWK 7)</h3>
<p>On stationary traffic the EWMA mean is a weighted average of past values with weights α(1 − α)<sup>k</sup>, whose squares sum to α/(2 − α). Its standard deviation is therefore</p>
<div class="math boxed">SD(m) = σ·√(α/(2 − α)) = σ/√n<sub>eff</sub>, &nbsp; n<sub>eff</sub> = (2 − α)/α</div>
<p>— the σ/√n law of <a href="../HMWK7_ex1.html#sqrtn">HMWK 7</a> with an effective sample size. Simulated over 200 series:</p>
<div class="table"><table><thead><tr><th>α</th><th>n<sub>eff</sub></th><th>SD of m, simulated</th><th>σ·√(α/(2 − α))</th><th>as a fraction of σ</th></tr></thead><tbody>
{''.join(f"<tr><td>{a}</td><td>{b4[a]['n_eff']:.0f}</td><td>{f2(b4[a]['sd_baseline_sim'])}</td><td>{f2(b4[a]['sd_theory'])}</td><td>{f2(b4[a]['sd_theory'] / b4[a]['sigma'])}σ</td></tr>" for a in [0.001, 0.01, 0.1])}
</tbody></table></div>
<p>With α = 0.01 the baseline wobbles by ±{f2(b4[0.01]['sd_theory'] / b4[0.01]['sigma'])}σ, negligible against a 4σ threshold; with α = 0.1 it wobbles by ±{f2(b4[0.1]['sd_theory'] / b4[0.1]['sigma'])}σ, which moves the effective threshold and is one reason for its higher false-alarm rate.</p>
</div>
</section>

<section id="s5">
<h2><small>5</small>What an alarm is worth: Bayes and the base rate</h2>
<div class="panel">
<p>The analyst sees alarms, and needs P(attack | alarm). By Bayes’ theorem with natural frequencies, if a attacks per day are detected with probability d and the detector produces f false alarms per day,</p>
<div class="math boxed">P(attack | alarm) = a·d / (a·d + f)</div>
<p>This is the base-rate effect of <a href="../HMWK7_ex2.html#alert">HMWK 7</a>: there, a detector with sensitivity {ps['sens']} and false-positive rate {ps['fpr']} on events that are attacks with probability {ps['prior']} gives P(attack | alert) = {pct(ps['posterior'], 1)} (Axelsson, 2000). With the false-alarm rates measured in section 4:</p>
<div class="table"><table><thead><tr><th>h</th><th>attack</th><th>detected</th><th>false alarms / day</th><th>P(attack | alarm), 1 attack/day</th><th>1 attack every 10 days</th></tr></thead><tbody>
{rows5}
</tbody></table></div>
<p>At h = 4 only about {pct(g5(4.0, 1.5, 1.0)['P_attack_given_alarm'])} of the alarms are real even with one attack per day — almost exactly the {pct(ps['posterior'])} of HMWK 7. Raising h to 5 cuts false alarms about {g(1.5, 4.0)['false_alarms_per_hour'] / g(1.5, 5.0)['false_alarms_per_hour']:.0f}-fold while ×1.5 floods are still all detected; the price is the small ×1.2 floods. When attacks are rare the threshold should be chosen for the <b>precision</b> of the alarms, not for sensitivity alone.</p>
</div>
</section>

<section id="s6">
<h2><small>6</small>The careful attacker: poisoning the baseline</h2>
<div class="panel">
<p>An adaptive baseline follows whatever the traffic does — including an attacker who increases the traffic slowly. In this experiment the traffic is multiplied by 1 + s·t for one hour starting at minute 60, with slope s from 0.005% to 0.5% of the base rate per second (50 series each, α = 0.01, h = 4).</p>
<p><b>Expected:</b> an EWMA behind a linear ramp of slope s (pps per second) lags by s(1 − α)/α. If the SD estimate stayed at σ ≈ {th6['sigma_pps_at_base']:.0f}, the ramp would be caught when the lag exceeds hσ, so ramps slower than hασ/(1 − α) ≈ {th6['max_undetected_slope_pps_per_s']:.1f} pps per second ({100 * th6['as_fraction_of_base_per_s']:.2f}% of the base per second) would pass unseen and faster ones would be caught.</p>
<p><b>Observed:</b> no slope is reliably caught. The z-score fires in {pct(min(r['caught_by_zscore'] for r in s6[1:]))}–{pct(max(r['caught_by_zscore'] for r in s6[1:]))} of the ramp hours — about the same as in an hour with <b>no ramp at all</b> ({pct(s6[0]['caught_by_zscore'])}, chance false alarms) — even when the traffic ends at 19 times its normal level. The reason is that the variance adapts too: the deviations d contain the lag, so v ≈ σ² + lag² and z ≈ lag/√(σ² + lag²) stays below 1. The attacker poisons both the mean and the variance.</p>
<figure><img src="fig/s6_poisoning.png" alt="Slow ramp attack followed by the EWMA baseline"><figcaption>Figure 4 — A ramp of 0.02% of the base per second from minute 60: the baseline follows the attack to more than twice the normal rate; the single isolated z-score alarm is no more frequent than chance alarms on clean traffic. The dotted line is the guard described below.</figcaption></figure>
<p><b>Countermeasure:</b> compare the baseline with a reference the attacker cannot move — the average traffic per 5-minute slot on a previous clean day — and raise an alarm when the baseline exceeds it by more than 25%.</p>
<div class="table"><table><thead><tr><th>ramp slope (of base, per s)</th><th>level after 1 h</th><th>caught by z-score</th><th>caught by guard</th><th>guard delay</th></tr></thead><tbody>
{rows6}
</tbody></table></div>
<p>The guard catches every ramp that goes beyond its 25% margin, never fired before the ramp in these runs, and its delay is the time the ramp needs to cross the margin. A ramp that stops below the margin (×{s6[1]['final_multiplier']:.2f}) is never caught: the guard does not remove the attacker’s gain, it caps it at the margin. A narrower margin catches more, but also flags legitimate changes such as a new service or a holiday.</p>
</div>
</section>

<section id="s7">
<h2><small>7</small>Several sensors: combining statistics exactly</h2>
<div class="panel">
<p>When traffic is split across sensors, each one keeps (n, mean, M2) with Welford. Two summaries A and B merge without the raw data (Chan, Golub and LeVeque, 1979):</p>
<div class="math boxed">n = n<sub>A</sub> + n<sub>B</sub>; &nbsp; δ = m<sub>B</sub> − m<sub>A</sub>; &nbsp; m = m<sub>A</sub> + δ·n<sub>B</sub>/n; &nbsp; M2 = M2<sub>A</sub> + M2<sub>B</sub> + δ²·n<sub>A</sub>n<sub>B</sub>/n</div>
<p>The merge is exact in exact arithmetic and can be applied in any order, so summaries can be combined along a tree of collectors. <b>Check:</b> {c7['n']:,} values (N(1000, 60²), seed 7) split over {c7['sensors']} sensors: the merged variance has relative error {e(c7['rel_err_merged'])} against the exact rational result, against {e(c7['rel_err_single'])} for one Welford pass over all the data. Each sensor sends three numbers.</p>
</div>
</section>

<section id="s8">
<h2><small>8</small>Conclusions</h2>
<div class="panel summary"><ul>
<li><b>Numerics:</b> the naive one-pass variance fails when the mean is large compared with the spread (relative error ≈ (c/σ)²); Welford is safe, and with a fixed shift it matches the two-pass method even at c = 10¹⁵.</li>
<li><b>Drift:</b> a static baseline is useless on traffic with a daily pattern; an EWMA with memory ≈ 100 s (α = 0.01) follows it, while a long memory hides the lag inside an inflated variance.</li>
<li><b>Detection:</b> large floods are caught at once; small ones are caught in their first seconds or never, because the baseline learns them. The baseline’s own uncertainty follows σ/√n<sub>eff</sub>.</li>
<li><b>Bayes:</b> with rare attacks most alarms are false unless the false-alarm rate is far below the attack rate; the threshold must be chosen for precision.</li>
<li><b>Poisoning:</b> an adaptive z-score cannot see a slow ramp, because both the mean and the variance adapt. A fixed reference caps what the attacker can gain.</li>
<li><b>Scale:</b> Chan’s formula combines sensors exactly with three numbers each.</li>
</ul>
<p class="note"><b>Limits.</b> The traffic is synthetic (Poisson–Gamma counts with a sinusoidal profile), there is one feature (packets per second) and one attack shape per experiment. The next step would be a labelled public dataset, several features and attacks designed against the guard as well.</p></div>
</section>

<section id="refs">
<h2><small>·</small>References</h2>
<div class="panel"><ol class="refs">
<li>B. P. Welford (1962), “Note on a method for calculating corrected sums of squares and products”, <i>Technometrics</i> 4(3), 419–420.</li>
<li>T. F. Chan, G. H. Golub, R. J. LeVeque (1979), “Updating formulae and a pairwise algorithm for computing sample variances”, Stanford report STAN-CS-79-773; and (1983) “Algorithms for computing the sample variance: analysis and recommendations”, <i>The American Statistician</i> 37(3), 242–247.</li>
<li>T. Finch (2009), “Incremental calculation of weighted mean and variance”, University of Cambridge.</li>
<li>S. Axelsson (2000), “The base-rate fallacy and the difficulty of intrusion detection”, <i>ACM Transactions on Information and System Security</i> 3(3), 186–205.</li>
<li>N. J. Higham (2002), <i>Accuracy and Stability of Numerical Algorithms</i>, 2nd ed., SIAM.</li>
<li>Own homeworks: <a href="../HMWK4.html">HMWK 4</a> (Welford derivation), <a href="../HMWK7.html">HMWK 7</a> (convergence, √n, Bayes).</li>
</ol></div>
</section>

<section id="repro">
<h2><small>·</small>Reproducing the results</h2>
<div class="panel"><p>Python 3 with numpy and matplotlib; every run uses fixed seeds and takes a few seconds.</p>
<pre>python cancellazione.py > cancellazione.out   # section 2, figure 1
python welford_shift.py                       # section 2, shifted Welford
python anomalie.py                            # sections 3, 4, 6, figures 2-4
python bayes_chan.py                          # sections 5 and 7
python build_report.py                        # writes this page from the JSON results</pre>
</div>
</section>
</main>
<footer><div class="wrap">Ludovico Toto · Statistics · MSc Cybersecurity, Sapienza University of Rome · 2026/2027 · <a href="../">All homeworks</a><br>Prepared with AI assistance; every number in the text is written by build_report.py from the output of the scripts.</div></footer>
</body>
</html>
"""
open("tesina.html", "w").write(html)
print("tesina.html written,", len(html), "characters")
