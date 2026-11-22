"""Section 2, last paragraph: at very large offsets the running mean of Welford is itself rounded.
Subtracting the first observation K (a fixed shift) before the update restores the accuracy of the
two-pass method on the same data. Uses the data and functions of cancellazione.py."""
import io
import json
import contextlib
import matplotlib
matplotlib.use("Agg")
with contextlib.redirect_stdout(io.StringIO()):
    import cancellazione as c

rif = c.due_passaggi(c.base)
rows = []
for k in [10, 13, 14, 15]:
    d = [x + 10.0 ** k for x in c.base]
    K = d[0]
    rows.append({"offset": 10.0 ** k,
                 "welford": abs(c.welford(d) - rif) / rif,
                 "welford_shifted": abs(c.welford([x - K for x in d]) - rif) / rif,
                 "two_pass_same_data": abs(c.due_passaggi(d) - rif) / rif})
json.dump(rows, open("results_shift.json", "w"), indent=1)
for r in rows:
    print(r)
