# Statistics — Homeworks

Ludovico Toto · MSc Cybersecurity, Sapienza University of Rome · 2026/2027

| Homework | Page |
|---|---|
| HMWK 1 — Exercise 1: Private key → public key with elliptic-curve scalar multiplication | https://lurbik.github.io/statistics/hmwk1.html |
| HMWK 1 — Exercise 2: From wallet seed to Ethereum address | https://lurbik.github.io/statistics/hmwk2.html |
| HMWK 2 — ECC, Caesar cipher and cryptanalysis | https://lurbik.github.io/statistics/Vero_HMWK2.html |
| HMWK 3 — Penetration scores: LLN, variance scaling and CLT with n systems and m attackers | https://lurbik.github.io/statistics/HMWK3.html |
| HMWK 4 — Welford's recurrences and sampling mean & variance (overview of Ex. 1 and Ex. 2) | https://lurbik.github.io/statistics/HMWK4.html |
| HMWK 5 — Riemann vs Lebesgue integration and the normal CDF (overview of Ex. 1 and Ex. 2) | https://lurbik.github.io/statistics/HMWK5.html |
| HMWK 6 — Statistical independence: contingency tables and the chi-square test | https://lurbik.github.io/statistics/HMWK6.html |
| HMWK 7 — Modes of convergence and Bayesian inference (overview of Ex. 1 and Ex. 2) | https://lurbik.github.io/statistics/HMWK7.html |
| HMWK 8 — Correlation, regression and the two regression lines | https://lurbik.github.io/statistics/HMWK8.html |
| HMWK 9 — Poisson process, Cauchy–Schwarz/Hölder and parabolic regression (overview of Ex. 1, 1.B and 2) | https://lurbik.github.io/statistics/HMWK9.html |
| HMWK 10 — GBM and Ornstein–Uhlenbeck, Poisson limit of the multinomial, Markov and Chebyshev (overview of Ex. 1, 2 and 3) | https://lurbik.github.io/statistics/HMWK10.html |
| Course project — Online statistics for network anomaly detection | https://lurbik.github.io/statistics/tesina/tesina.html |

## Files
- `hmwk1.html` — HMWK 1, exercise 1. Toy curve y² = x³ + 7 (mod 17): point addition, scalar multiplication Q = kG (repeated addition and double-and-add), step-by-step canvas visualisation, statistical exploration and discussion. Plain HTML/CSS/JavaScript, no libraries.
- `hmwk2.html` — HMWK 1, exercise 2. Ethereum wallet pipeline (BIP-39 → BIP-32/44 → secp256k1 → Keccak-256 → EIP-55) computed live in the browser with ethers.js, statistical tests on the hash-based steps, historical context. Links back to the relevant sections of exercise 1.
- `metamask.png` — screenshot used in HMWK 1 exercise 2, section 9 (test mnemonic imported in MetaMask).
- `Vero_HMWK2.html` — HMWK 2. One message encrypted with didactic EC ElGamal on secp256k1 and with the Caesar cipher; frequency-based (chi-squared) cryptanalysis of Caesar, empirical evaluation across ciphertext lengths, attack on a restricted ECC key space, structural comparison and self-tests. Plain HTML/CSS/JavaScript, no libraries.
- `HMWK3.html` — HMWK 3. Monte Carlo simulation of Bernoulli and Rademacher penetration scores for n systems and m attackers: distributions of Sₙ, Sₙ/n and Sₙ/√n, LLN, variance under the three normalizations, CLT, aggregate score and effect of m, self-tests and CSV export. Plain HTML/CSS/JavaScript, no libraries, synthetic data only.
- `HMWK4.html` — HMWK 4 overview page linking the two exercises.
- `HMWK4_ex1.html` — HMWK 4, exercise 1. Derivation of Welford's recurrences for the sum of squares and the variance from Knuth's update of the mean, three-line implementation, interactive step-by-step trace and a numerical-stability comparison with the textbook formula.
- `HMWK4_ex2.html` — HMWK 4, exercise 2. m hackers × n systems with scores in [0, 10] from a chosen distribution; per-hacker sampling mean and variance computed with Welford, averages compared with μ and σ², variability versus n, confidence-interval coverage, self-tests and CSV export.
- `HMWK5.html` — HMWK 5 overview page linking the two exercises.
- `HMWK5_ex1.html` — HMWK 5, exercise 1. Riemann (left, midpoint, trapezoid, Simpson) and Lebesgue (lower, upper, mid-level, sampled) sums for nine functions including 1/√x, sin x / x, the Dirichlet and Thomae functions; accuracy, empirical order of convergence, cost to reach a tolerance and discussion of where the approaches differ.
- `HMWK5_ex2.html` — HMWK 5, exercise 2. Standard normal CDF: Liouville's theorem and why Φ is not elementary, the error function, seven numerical methods (trapezoid, Simpson, two erf series, continued fraction, hybrid, Abramowitz & Stegun 26.2.17), accuracy against Wikipedia and mpmath reference values, tail behaviour, convergence and benchmark.
- `HMWK6.html` — HMWK 6. Contingency table built from raw records (Titanic, synthetic penetration attempts or any pasted CSV), joint, marginal and conditional frequencies, expected counts under independence, Pearson residuals and mosaic plots, chi-square statistic with p-value, Cramér's V, permutation test, stratified analysis and discussion of association versus causality (confounding, Simpson's paradox).
- `HMWK7.html` — HMWK 7 overview page linking the two exercises.
- `HMWK7_ex1.html` — HMWK 7, exercise 1. Almost-sure, in-probability, mean-square and in-distribution convergence: definitions, implications with simulated counterexamples, weak and strong LLN, CLT and Berry–Esseen rate, why √n appears (additivity of variance, effect of correlation on standard errors).
- `HMWK7_ex2.html` — HMWK 7, exercise 2. Conditional probability and Bayes' theorem: prior, likelihood and posterior in an intrusion-alert example (base rates), Beta–Binomial inference for an exploit's success rate with prior sensitivity and sequential updating, Normal–Normal model, and p-values versus posterior probabilities.
- `HMWK8.html` — HMWK 8. Pearson correlation and its properties, the least-squares problem for y = a + b·x solved as the minimum of a functional of (a, b) (completing the square and normal equations with Sylvester's criterion), the two regression lines and the identity r = sign·√(b_yx·b_xy), an interactive lab for any dataset (synthetic, Anscombe's quartet, pasted CSV or clicked points), a proof that independence implies uncorrelation with exact counterexamples to the converse, and a simulation of √n·r for independent and dependent-but-uncorrelated pairs. Plain HTML/CSS/JavaScript, no libraries.
- `HMWK9.html` — HMWK 9 overview page linking the three parts below.
- `HMWK9_ex1.html` — HMWK 9, Ex. 1. Poisson process of rate λ: proofs from the definition (counts Poisson(λt), interarrival times iid Exp(λ), arrival times Erlang(n, λ), memorylessness, conditional uniformity), three simulation methods (exponential gaps, Poisson count + uniform points, Bernoulli grid with its exact Binomial law), empirical vs theoretical distributions with histograms, ECDFs, Kolmogorov–Smirnov and χ² tests, and two biased ways of measuring gaps with exact formulas.
- `HMWK9_ex1b.html` — HMWK 9, Ex. 1.B. Cauchy–Schwarz inequality (four proofs, equality case) and why it normalises r; Young's and Hölder's inequalities (1 < p < ∞ and the extreme case p = 1), Lyapunov and Minkowski; an interactive check on editable vectors, robust to overflow.
- `HMWK9_ex2.html` — HMWK 9, Ex. 2. Least-squares parabola y = a + bx + cx² (normal equations, uniqueness with ≥ 3 distinct x, stable QR solution), the coefficient of determination R² and its differences from the linear case, the exact condition for R² = r² (1 − R² = (1 − r²)(1 − partial r²)), adjusted R² and the F test, and an interactive lab (synthetic data, Anscombe II, pasted CSV or clicked points).
- `HMWK10.html` — HMWK 10 overview page linking the three exercises below.
- `HMWK10_ex1.html` — HMWK 10, Ex. 1. The path simulator of HMWK 9 modified to generate geometric Brownian motion and Ornstein–Uhlenbeck paths driven by the same noise (Brownian, or compensated Poisson from HMWK 9): Itô solutions, exact moments and laws, exact schemes vs Euler–Maruyama, bands, variances, distributions at T and memory compared with the theory.
- `HMWK10_ex2.html` — HMWK 10, Ex. 2. Rare-category multinomial counts (p_i = λ_i/n) converge to independent Poisson(λ_i): proof via the probability mass function and via generating functions, Le Cam's bound Λ²/n with the exact total-variation distance for every n, and a simulation with χ² tests against the exact law and the limit.
- `HMWK10_ex3.html` — HMWK 10, Ex. 3. Markov's and Chebyshev's inequalities: proofs for any distribution and explicitly for discrete and continuous ones, equality cases, generalisations (moments, Chernoff, Cantelli), exact tails of nine distributions against the bounds, and the Chebyshev sample size for the sample mean.
- `tesina/` — Course project (mini thesis). `tesina.pdf` / `tesina.html` plus the Python scripts that produce every figure and number (`cancellazione.py`, `welford_shift.py`, `anomalie.py`, `bayes_chan.py`, `build_report.py`). Synthetic traffic only.

All wallet examples use the public test mnemonic `test test … junk`; no real wallet is involved. All other data is synthetic and generated in the browser.
