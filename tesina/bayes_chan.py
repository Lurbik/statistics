"""Sections 5 and 7 of the report.

Section 5: how many of the detector's alarms are real attacks (Bayes, base rate).
Section 7: combining the statistics of several sensors exactly (Chan, Golub, LeVeque 1979).
"""
import json
import random
from fractions import Fraction

RES = json.load(open("results_anomalie.json"))

# ---------------------------------------------------------------- Section 5
# Event-level view: an analyst sees alarm episodes. Per day: attacks a, detected with probability d;
# false alarm episodes f per hour (measured in section 4, alpha = 0.01).
# Precision = P(attack | alarm) = a*d / (a*d + 24*f)   (Bayes with natural frequencies).
rows5 = []
for h in [3.0, 4.0, 5.0, 6.0]:
    for factor in [1.2, 1.5]:
        r = next(x for x in RES["section4"] if x["h"] == h and x["factor"] == factor and x["alpha"] == 0.01)
        fa_day = 24 * r["false_alarms_per_hour"]
        for attacks_per_day in [1.0, 0.1]:
            tp = attacks_per_day * r["detected"]
            prec = tp / (tp + fa_day) if tp + fa_day > 0 else float("nan")
            rows5.append({"h": h, "attack": factor, "attacks_per_day": attacks_per_day,
                          "detection": r["detected"], "false_alarms_per_day": fa_day,
                          "P_attack_given_alarm": prec})

# Per-second view with the same numbers as HMWK 7 (sensitivity 0.99, false-positive rate 0.01):
# with 1 attack second in 1000 the posterior is 9 %.
def posterior(prior, sens, fpr):
    return sens * prior / (sens * prior + fpr * (1 - prior))

per_second = {"prior": 0.001, "sens": 0.99, "fpr": 0.01, "posterior": posterior(0.001, 0.99, 0.01)}

# ---------------------------------------------------------------- Section 7
def welford(xs):
    n, m, M2 = 0, 0.0, 0.0
    for x in xs:
        n += 1
        d = x - m
        m += d / n
        M2 += d * (x - m)
    return n, m, M2


def chan(a, b):
    na, ma, M2a = a
    nb, mb, M2b = b
    n = na + nb
    d = mb - ma
    return n, ma + d * nb / n, M2a + M2b + d * d * na * nb / n


random.seed(7)
data = [random.gauss(1000.0, 60.0) for _ in range(80000)]
k = 8
parts = [data[i::k] for i in range(k)]            # 8 sensors, each sees its own share of the traffic
stats = [welford(p) for p in parts]
merged = stats[0]
for s in stats[1:]:
    merged = chan(merged, s)
single = welford(data)
exact_vals = [Fraction(x) for x in data]
em = sum(exact_vals) / len(exact_vals)
ev = sum((x - em) ** 2 for x in exact_vals) / (len(exact_vals) - 1)
res7 = {"sensors": k, "n": len(data),
        "var_merged": merged[2] / (merged[0] - 1), "var_single_pass": single[2] / (single[0] - 1),
        "var_exact": float(ev),
        "rel_err_merged": abs(merged[2] / (merged[0] - 1) - float(ev)) / float(ev),
        "rel_err_single": abs(single[2] / (single[0] - 1) - float(ev)) / float(ev),
        "mean_merged": merged[1], "mean_exact": float(em),
        "memory_per_sensor": "3 numbers (n, mean, M2)"}

out = {"section5": rows5, "section5_per_second": per_second, "section7": res7}
json.dump(out, open("results_bayes_chan.json", "w"), indent=1)
for r in rows5:
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
print(per_second)
print(res7)
