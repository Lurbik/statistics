import random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

random.seed(42)


def welford(dati):
    n = 0
    m = 0
    S = 0
    for x in dati:
        n = n + 1
        d = x - m
        m = m + (d / n)
        S = S + d * (x - m)
    return S / (n - 1)


def ingenua(dati):
    somma = 0
    somma_quadrati = 0
    n = 0
    for x in dati:
        n = n + 1
        somma = somma + x
        somma_quadrati = somma_quadrati + (x ** 2)
    return (somma_quadrati - (somma ** 2) / n) / (n - 1)


def due_passaggi(dati):
    n = 0
    scarti = 0
    somma = 0
    for x in dati:
        n = n + 1
        somma = somma + x
    m = somma / n
    for x in dati:
        scarti = scarti + ((x - m) ** 2)
    return scarti / (n - 1)


base = [random.gauss(0, 1) for _ in range(10000)]
offsets = [10.0 ** k for k in range(16)]
err_ing, err_wel = [], []
print(f"{'offset':>8} {'rif':>10} {'ingenua':>12} {'welford':>12}")
for c in offsets:
    dati = [x + c for x in base]
    rif = due_passaggi(base)
    e_i = abs(ingenua(dati) - rif) / rif
    e_w = abs(welford(dati) - rif) / rif
    err_ing.append(e_i if e_i > 0 else 1e-17)
    err_wel.append(e_w if e_w > 0 else 1e-17)
    print(f"{c:8.0e} {rif:10.6f} {e_i:12.2e} {e_w:12.2e}")

plt.figure(figsize=(7, 4.2))
plt.plot(offsets, err_ing, "o-", label="naive formula")
plt.plot(offsets, err_wel, "s-", label="Welford")
plt.axhline(1, color="grey", ls="--", lw=1)
plt.xscale("log")
plt.yscale("log")
plt.xlabel("offset c added to N(0,1) data")
plt.ylabel("relative error of the variance")
plt.title("Catastrophic cancellation (n = 10 000)")
plt.grid(True, which="major", alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig("fig/cancellazione.png", dpi=200)
