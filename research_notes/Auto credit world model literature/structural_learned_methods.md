# Structural-plus-learned scenario generation: methodological prior art (equations from theory, data for calibration)

Reading note on evidence quality (applies to every section).

**Citations** carry one of two tags:

- **[S]** = surfaced by a web search in this session (22 Dec 2026). I saw the title, venue and a snippet or abstract, not the full text.
- **[M]** = canonical reference cited from memory with its standard DOI or arXiv link. The link was not opened in this session. Where I am unsure of a detail, the entry says so.

- **[F]** = full text read in this session (arXiv PDF downloaded with curl and text-extracted). Title, authors and the cited content were seen directly.

Access history: at first no full text could be opened (arxiv.org fetches refused). Later in the session arxiv.org became reachable by curl and 25 arXiv papers were read in full text; these are tagged [F]. Journal sites, RePEc, Zenodo, SSRN and NBER PDFs remained unreachable (NBER returned 403 for the working-paper PDF; not retried), so non-arXiv sources are still [S] or [M].

**Equations** carry one of three labels:

- **[EQ-as-published]** = copied from the source's full text read in this session, with the source's equation number. Notation is the source's, transcribed to plain text. Where the equation comes from a secondary paper that restates an older result (for example the Vasicek model as stated in Rutkowski and Tarca), the label says so.
- **[EQ-recalled]** = the standard published form, written from memory. Not checked against the original; no equation numbers. Treat as "as published, pending verification".
- **[EQ-paraphrased]** = my own formalisation of what the source describes. The source's exact functional form or notation is not known to me. Do not present these as the authors' equations.

PDF text extraction garbles sub- and superscripts; I reconstructed them from context and flag the one place where an exponent was ambiguous. Page and volume numbers tagged [M] and all [EQ-recalled] formulas should be checked before they go into a formal document.

## 1. Neurosymbolic and hybrid modeling: how equations are combined with learned components

### Takeaway
There is a mature, well-cited toolkit for fusing known equations with learned parts, in three flavours: equations as a soft penalty in the loss (PINNs), equations as the hard skeleton with learned terms inside them (universal differential equations, grey-box models), and fully learned dynamics with optional structural priors (neural ODEs). The design the project has in mind (fixed causal structure, data only sets speeds and strengths) is the most constrained end of the second flavour, and is closer to classical parameter estimation of a mechanistic model than to most of what is published under "hybrid ML".

### Cited Findings
- Raissi, Perdikaris and Karniadakis (2019), "Physics-informed neural networks: A deep learning framework for solving forward and inverse problems involving nonlinear partial differential equations", Journal of Computational Physics 378, 686-707. A neural network approximates the solution and the governing equation's residual is added to the training loss; the "inverse problem" mode estimates unknown equation coefficients from data. [M] — [DOI](https://doi.org/10.1016/j.jcp.2018.10.045)
- Karniadakis, Kevrekidis, Lu, Perdikaris, Wang and Yang (2021), "Physics-informed machine learning", Nature Reviews Physics 3, 422-440. Review that classifies ways of embedding physics: observational, inductive (architecture) and learning (loss) biases. [M] — [DOI](https://doi.org/10.1038/s42254-021-00314-5)
- Rackauckas, Ma, Martensen, Warner, Zubov, Supekar, Skinner, Ramadhan and Edelman (2020), "Universal Differential Equations for Scientific Machine Learning", arXiv:2001.04385. Mechanistic differential equations with embedded universal approximators standing in for unknown terms; the search snippet notes the paper names macroeconomics among fields where mechanistic models dominate. [S] — [author-hosted PDF](https://math.mit.edu/~edelman/publications/universal-differential.pdf)
- Chen, Rubanova, Bettencourt and Duvenaud (2018), "Neural Ordinary Differential Equations", NeurIPS 2018. The right-hand side of an ODE is a neural network trained through the solver; no structure is imposed unless added. [M] — [arXiv:1806.07366](https://arxiv.org/abs/1806.07366)
- Psichogios and Ungar (1992), "A hybrid neural network-first principles approach to process modeling", AIChE Journal 38(10), 1499-1511. The early grey-box reference: balance equations are kept and a neural network supplies an unknown rate term. [M] — [DOI](https://doi.org/10.1002/aic.690381003)
- Yin, Le Guen, Dona, de Bezenac, Ayed, Thome and Gallinari (2021), "Augmenting Physical Models with Deep Networks for Complex Dynamics Forecasting" (APHYNITY), ICLR 2021. Decomposes dynamics into a known physical part plus a learned residual, with the residual penalised so the physics explains as much as possible. [M] — [arXiv:2010.04456](https://arxiv.org/abs/2010.04456)
- von Rueden et al. (2021), "Informed Machine Learning: A Taxonomy and Survey of Integrating Prior Knowledge into Learning Systems", IEEE Transactions on Knowledge and Data Engineering. [M] — [arXiv:1903.12394](https://arxiv.org/abs/1903.12394)
- Willard, Jia, Xu, Steinbach and Kumar (2022), "Integrating Scientific Knowledge with Machine Learning for Engineering and Environmental Systems", ACM Computing Surveys. Survey of hybrid mechanistic-ML designs, including residual modelling and ML-calibrated simulators. [M] — [arXiv:2003.04919](https://arxiv.org/abs/2003.04919)
- Ha and Schmidhuber (2018), "World Models", arXiv:1803.10122. The reference point for the term "world model" in ML: a fully learned latent dynamics model with no imposed equations. [M] — [arXiv:1803.10122](https://arxiv.org/abs/1803.10122)
- Samadi and Schuppert (2026), "From Hybrid Mechanistic-Data-Driven Modeling Toward Neuro-Symbolic AI: What, Why, and How", arXiv:2607.22811 (RWTH Aachen). Reconstructs hybrid model designs as instances of a neuro-symbolic interface ("Hybrid-to-NeSy"): mechanistic knowledge on the language side, learned modules on the belief side, validity domains and constraints on the logic side. Motivated by process engineering; not a finance application. [F] — [arXiv PDF](https://arxiv.org/pdf/2607.22811)
- Andreoni, Ronzani, Ghidini, Daniele and van Krieken (2026), "Neurosymbolic Learning of Interpretable World Models", arXiv:2610.19955. Concept-Grounded World Models: concepts learned from observations using knowledge expressed in temporal logic, with planning as differentiable reasoning. The "symbolic" part is logic over discrete states, not difference equations; a reinforcement-learning setting, not economics. [F] — [arXiv PDF](https://arxiv.org/pdf/2610.19955)
- Kaufmann, Neubürger, Walters, Kopinski and Marković (2026), "The CRISTAL Method: Neurosymbolic analysis from AI-synthesized world models", arXiv:2606.29799. A neurosymbolic framework for automating analysis workflows with fundamental investment analysis as the main use case. Abstract and title page read; the 88% asset-classification figure is from the search snippet and I did not locate it in the text. [F for bibliographic details, S for the 88% figure] — [arXiv PDF](https://arxiv.org/pdf/2606.29799)
- Ray (2026), "ARTEMIS: A Neuro-Symbolic Framework for Economically Constrained Market Dynamics", arXiv:2603.18107 (single author, BITS Pilani). Laplace-neural-operator encoder, a neural SDE regularised by a Feynman-Kac PDE residual and a market-price-of-risk penalty, and a symbolic bottleneck that distils trading rules. Evaluated on high-frequency and limit-order-book datasets (Jane Street, Optiver, a synthetic crash-regime set) for directional accuracy. It is a short-horizon price-forecasting model, not a macro or credit scenario generator. [F] — [arXiv PDF](https://arxiv.org/pdf/2603.18107)
- Fan, Qiao, Jiao, Gu, Li and Lu (2023), "Deep Learning for Solving and Estimating Dynamic Macro-Finance Models", arXiv:2305.09783. Uses PINN-style deep learning to solve and estimate continuous-time general equilibrium models simultaneously; examples are industrial dynamics of firms and macro models with financial frictions. [F] — [arXiv PDF](https://arxiv.org/pdf/2305.09783)
- Wu and Guo (2024), "Deep-MacroFin" (arXiv:2408.10368). Per the snippet, a deep-learning solver for continuous-time economic models with Hamilton-Jacobi-Bellman equations. [S] — [arXiv PDF](https://www.arxiv.org/pdf/2408.10368v1)
- Scheidegger (2026), text on deep learning for solving and estimating dynamic economic models (arXiv:2605.14493; exact title not confirmed, not downloaded). [S] — [arXiv HTML](https://arxiv.org/html/2605.14493)
- Naik, Joshi, Dandekar, Dandekar and Panat (2025), "BULL-ODE: Bullwhip Learning with Neural ODEs and Universal Differential Equations under Stochastic Demand", arXiv:2509.18105. Compares a fully learned neural ODE with a UDE that keeps the inventory conservation equation and order-up-to structure and learns a small residual, to quantify "when structure helps or hurts" forecasting. The base model is a classic system-dynamics inventory loop, which makes this the closest worked example found of "SD structure plus small learned term". [F] — [arXiv PDF](https://arxiv.org/pdf/2509.18105)

### Core formulations

**PINN (Raissi, Perdikaris, Karniadakis)** [EQ-as-published, from the two arXiv preprints that were merged into the 2019 JCP paper: Part I arXiv:1711.10561 eqs. (1), (2), (4); Part II arXiv:1711.10566 eqs. (1), (2), (5). The JCP version's own equation numbers were not seen.] — [Part I](https://arxiv.org/pdf/1711.10561); [Part II](https://arxiv.org/pdf/1711.10566)

Forward problem (Part I, "data-driven solutions"):

```
u_t + N[u] = 0,   x ∈ Ω, t ∈ [0, T]                    (Part I, eq. 1)
f := u_t + N[u]                                         (Part I, eq. 2)
MSE = MSE_u + MSE_f                                     (Part I, eq. 4)
   MSE_u = (1/N_u) Σ_{i=1..N_u} | u(t_u^i, x_u^i) − u^i |^2
   MSE_f = (1/N_f) Σ_{i=1..N_f} | f(t_f^i, x_f^i) |^2
```

u(t, x) is approximated by a deep neural network; f is obtained from it by automatic differentiation. {t_u^i, x_u^i, u^i} are initial and boundary data; {t_f^i, x_f^i} are collocation points. The paper states MSE_f "enforces the structure imposed by" the equation and acts as a regulariser.

Inverse problem (Part II, "data-driven discovery" — the mode relevant to calibrating link strengths):

```
u_t + N[u; λ] = 0,   x ∈ Ω, t ∈ [0, T]                 (Part II, eq. 1)
f := u_t + N[u; λ]                                      (Part II, eq. 2)
MSE = MSE_u + MSE_f                                     (Part II, eq. 5)
   MSE_u = (1/N) Σ_{i=1..N} | u(t_u^i, x_u^i) − u^i |^2
   MSE_f = (1/N) Σ_{i=1..N} | f(t_u^i, x_u^i) |^2
```

Here the parameters λ of the operator are learned jointly with the network weights, and the residual is evaluated at the data points themselves. Part II's worked example is Burgers' equation u_t + λ_1 u u_x − λ_2 u_xx = 0 (eq. 3). The equation is a soft constraint: penalised, not enforced.

**Neural ODE (Chen et al. 2018)** [EQ-as-published, arXiv:1806.07366 eqs. (1), (2)] — [arXiv PDF](https://arxiv.org/pdf/1806.07366)

```
h_{t+1} = h_t + f(h_t, θ_t)                             (eq. 1: residual-network update, an Euler step)
dh(t)/dt = f(h(t), t, θ)                                (eq. 2: continuous limit, f a neural network)
```

The paper presents (1) as the discrete update of residual networks and (2) as its continuous limit; the output is the ODE solution at time T, and gradients are obtained by the adjoint method. No structure is imposed on f. Note that eq. (1) has exactly the algebraic shape of a stock-flow difference equation; the difference is that f is unconstrained.

**Universal differential equation (Rackauckas et al. 2020)** [EQ-as-published, arXiv:2001.04385 eqs. (1), (2), (3)] — [arXiv PDF](https://arxiv.org/pdf/2001.04385)

Most general form — "a forced stochastic delay partial differential equation defined with embedded universal approximators":

```
N[ u(t), u(α(t)), W(t), U_θ(u, β(t)) ] = 0              (eq. 1)
```

α(t) is a delay function, W(t) the Wiener process, U_θ a universal approximator. The paper notes a neural ODE u' = NN_θ(u, t) is the special case defined entirely by a neural network. Its motivating example starts from Lotka-Volterra,

```
ẋ = α x − β x y
ẏ = γ x y − δ y                                         (eq. 2)
```

and, assuming the scientist knows the birth rate α and assumes linear decay of y, proposes the "knowledge-based" universal ODE

```
ẋ =  α x   + U_1(θ, x, y)
ẏ = −θ_1 y + U_2(θ, x, y)                               (eq. 3)
```

Known terms are kept (one with a known coefficient α, one with a learned coefficient θ_1); the unknown interaction terms are neural networks. The paper then applies SINDy to the trained U_1, U_2 to recover symbolic terms.

**Grey-box / residual hybrid (APHYNITY, Yin et al. 2021)** [EQ-as-published, arXiv:2010.04456 eqs. (1)-(4)] — [arXiv PDF](https://arxiv.org/pdf/2010.04456)

```
dX_t/dt = F(X_t)                                                                  (eq. 1)
min_{F_p ∈ 𝓕_p, F_a ∈ 𝓕}  ‖F_a‖   subject to  ∀X ∈ 𝒟, ∀t:  dX_t/dt = (F_p + F_a)(X_t)   (eq. 2)
min_{θ_p, θ_a}  ‖F_a^{θ_a}‖   subject to  ∀i, ∀k:  X̃^{(i)}_{kΔt} = X^{(i)}_{kΔt}          (eq. 3, trajectory form)
L_{λ_j}(θ_p, θ_a) = ‖F_a^{θ_a}‖ + λ_j · L_traj(θ_p, θ_a)                           (eq. 4, Lagrangian relaxation)
```

F_p is the physical (known, parametric) model, F_a the neural augmentation, X̃ the numerically integrated trajectory. The paper proves the minimising pair is unique when 𝓕_p is a Chebyshev set (its Proposition 2). Minimising ‖F_a‖ forces the known equations to explain as much as they can.

**SD structure with a small learned term (BULL-ODE, Naik et al. 2025)** [EQ-as-published, arXiv:2509.18105 eqs. (1)-(3)] — [arXiv PDF](https://arxiv.org/pdf/2509.18105)

```
dI(t)/dt = O(t) − D(t)                                                   (eq. 1: inventory balance, kept exactly)
dO(t)/dt = (1/τ) [ D(t) + α( I_target − I(t) ) − O(t) ]                  (eq. 2: order-up-to policy)
dO(t)/dt = (1/τ) [ D(t) + α( I_target − I(t) ) − O(t) ] + g_φ(I(t), O(t), D(t))   (eq. 3: UDE version)
```

I = inventory, O = ordering rate, D = demand, τ = "inventory adjustment time constant", α = "stock correction coefficient", g_φ = a small neural network. Equations (1)-(2) are a textbook stock-and-adjustment loop with one speed (τ) and one strength (α) — the same parameter types the project intends to calibrate.

**Physics-informed loss in a finance "neuro-symbolic" model (ARTEMIS, Ray 2026)** [EQ-as-published, arXiv:2603.18107 section 4.2; these displayed equations are unnumbered in the text I extracted] — [arXiv PDF](https://arxiv.org/pdf/2603.18107)

```
Latent neural SDE (appendix eq. 5):   dz(t) = μ_θ(z(t), t) dt + σ_φ(z(t), t) dW(t),   z(0) = z_0
Feynman-Kac residual:                 R_FK = ∂V/∂t + μ·∇_z V + ½ tr( σ σᵀ ∇²_z V )
                                      L_PDE = (1/N) Σ_i R_FK(z_i, t_i)²
Total loss:                           L_total = L_forecast + λ_1 L_PDE + λ_2 L_MPR + λ_3 L_consist
```

V is an auxiliary pricing network; L_MPR bounds the instantaneous Sharpe ratio. The "theory" imposed is a no-arbitrage condition as a soft penalty (PINN-style), not causal links between economic variables.

**The project's own position on this spectrum** [EQ-paraphrased; my framing, not from any source]

```
x_{t+1} = x_t + Δt · g(x_t, z_t; θ)        g fixed by theory, θ = speeds and strengths
```

This is the UDE form with U_θ removed, or the APHYNITY form with F_a = 0 (optionally retained as a penalised misspecification check).

### Inferences
- The economics and finance uses of PINNs and deep solvers found here (Fan et al., Deep-MacroFin, Scheidegger) use the network to *solve* an equilibrium model whose equations are given. That is a different job from simulating a disequilibrium feedback system forward to get a scenario distribution.
- The project's design sits at the "all structure, few free parameters" end. Its natural methodological home is Bayesian calibration of a mechanistic simulator (sections 3 and 7); the ML literature mainly contributes the option of a penalised learned residual as a misspecification check.
- The label "neurosymbolic world model" is in active use in 2026 preprints, including in finance, so novelty should not be claimed for the label. Having now read them: none does what the project intends. ARTEMIS imposes no-arbitrage on a high-frequency price forecaster; CRISTAL automates investment-analysis workflows; the Andreoni et al. world model uses temporal logic over discrete states for planning; Samadi-Schuppert is a conceptual mapping from process engineering. None is a causal difference-equation model of a market calibrated to produce a scenario distribution.
- BULL-ODE is the nearest methodological template found: a system-dynamics loop kept intact, with time constant and gain as parameters and an optional small learned residual. Its domain is inventory control, with synthetic demand.

### Gaps
- CRISTAL (arXiv:2606.29799), the Andreoni et al. paper and Samadi-Schuppert were read at the level of title page and abstract plus targeted searches of the text, not end to end. arXiv:2605.14493 (Scheidegger) and 2408.10368 (Deep-MacroFin) were not downloaded.
- The published JCP version of the PINN paper was not seen; equations come from the two arXiv preprints.
- Not searched: Hamiltonian or Lagrangian neural networks, and latent-dynamics world models of the Dreamer family; they are fully learned and judged out of scope.

## 2. Equation discovery from data and its limits on short, noisy economic series

### Takeaway
Equation-discovery and causal-discovery methods are designed for regimes with hundreds to thousands of clean observations, and their own literature documents failure modes (noise in derivatives, non-unique sparse models, stationarity and no-hidden-confounder assumptions) that are the normal condition for quarterly economic data. This supports taking structure from theory; I found very little direct testing of these tools on real macro or credit series.

### Cited Findings
- Brunton, Proctor and Kutz (2016), "Discovering governing equations from data by sparse identification of nonlinear dynamical systems", PNAS 113(15), 3932-3937. SINDy: sparse regression of estimated derivatives onto a library of candidate terms. [M] — [DOI](https://doi.org/10.1073/pnas.1517384113)
- SINDy's regression target and library terms are both built from measured data, so noise contaminates both; finite differences amplify noise, motivating weak-form and orthogonal-distance variants. [S] — ["Overcoming error-in-variable problem in data-driven model discovery by orthogonal distance regression", arXiv:2507.23426](https://arxiv.org/pdf/2507.23426)
- A 2026 engineering introduction states that trajectories that are too short, sampled too infrequently or started from a narrow range of initial conditions may fail to resolve the dynamics and lead to incorrect identification, and that the sparsity level needs tuning. [S] — ["An Introduction to Sparse Identification of Nonlinear Dynamics for Engineering Applications", arXiv:2607.15077](https://arxiv.org/pdf/2607.15077)
- "A toolkit for data-driven discovery of governing equations in high-noise regimes" (arXiv:2111.04870; I believe the authors are Delahunt and Kutz, not confirmed). Several sparse models can fit derivatives well yet give different trajectories when integrated. [S] — [arXiv PDF](https://arxiv.org/pdf/2111.04870)
- Li, Li and Lin (2025), Physica A 675 (exact title not confirmed). Applies SINDy variants (SINDy-SR3, ensemble SINDy) to economic systems and reports that Kalman and Savitzky-Golay filtering improve robustness; the snippet does not say what real data or sample sizes were used. [S] — [RePEc record](https://ideas.repec.org/a/eee/phsmap/v675y2025ics0378437125005138.html)
- Udrescu and Tegmark (2020), "AI Feynman: A physics-inspired method for symbolic regression", Science Advances 6(16), eaay2631. Symbolic regression exploiting separability, symmetry and units; benchmarked on physics formulas. [M] — [DOI](https://doi.org/10.1126/sciadv.aay2631)
- Cranmer (2023), "Interpretable Machine Learning for Science with PySR and SymbolicRegression.jl", arXiv:2305.01582. Evolutionary symbolic regression library. [M] — [arXiv:2305.01582](https://arxiv.org/abs/2305.01582)
- Granger (1969), "Investigating Causal Relations by Econometric Models and Cross-spectral Methods", Econometrica 37(3), 424-438. Predictive causality; silent on contemporaneous structure and hidden common drivers. [M] — [DOI](https://doi.org/10.2307/1912791)
- Runge, Nowack, Kretschmer, Flaxman and Sejdinovic (2019), "Detecting and quantifying causal associations in large nonlinear time series datasets", Science Advances 5(11), eaau4996. PCMCI; per the snippet, framed for dozens to hundreds of variables with sample sizes of a few hundred or more. [S] — [DLR-hosted PDF](https://elib.dlr.de/131630/1/Runge_ScienceAdvances_2019.pdf)
- PCMCI assumes stationarity, lagged dependencies and causal sufficiency. [S] — ["A Survey on Causal Discovery Methods for I.I.D. and Time Series Data", arXiv:2303.15027](https://arxiv.org/pdf/2303.15027)
- Small samples make conditional-independence tests return sparser graphs (fewer true edges). [S] — ["Causal Discovery in Semi-Stationary Time Series", arXiv:2407.07291](https://arxiv.org/pdf/2407.07291)
- A 2023 Sandia report is summarised in search as stating PCMCI needs unrealistic sample sizes for acceptable performance on some test systems; the snippet was truncated. [S] — [OSTI record](https://www.osti.gov/servlets/purl/1991387)
- Autocorrelation degrades conditional-independence testing and inflates false positives at small N. [S] — [Runge, PCMCI+, arXiv:2003.03685](https://arxiv.org/pdf/2003.03685); [Gerhardus and Runge, LPCMCI, arXiv:2007.01884](https://arxiv.org/pdf/2007.01884)
- "Beyond Predictions in Neural ODEs: Identification and Interventions" (arXiv:2106.12430). Per the snippet, regularised neural ODEs can recover dynamics and causal structure in the settings studied. [S] — [arXiv PDF](https://arxiv.org/pdf/2106.12430)

### Core formulations

**SINDy (Brunton, Proctor, Kutz 2016)** [EQ-as-published, from the arXiv preprint of the PNAS paper, arXiv:1509.03580, eqs. (1)-(3), (7)-(10); PNAS equation numbers may differ] — [arXiv PDF](https://arxiv.org/pdf/1509.03580)

```
General sparse regression:   y = Θ ξ                                            (eq. 1)
LASSO:                       ξ = argmin_{ξ'}  ‖Θ ξ' − y‖_2 + λ ‖ξ'‖_1            (eq. 2)
Dynamics assumed:            ẋ(t) = f(x(t))                                     (eq. 3)
Identification problem:      Ẋ = Θ(X) Ξ,     Ξ = [ ξ_1  ξ_2  ...  ξ_n ]         (eq. 7)
Recovered model, row k:      ẋ_k = f_k(x) = Θ(xᵀ) ξ_k                           (eq. 8)
Overall model:               ẋ = f(x) = Ξᵀ ( Θ(xᵀ) )ᵀ                           (eq. 9)
With noisy derivatives:      Ẋ = Θ(X) Ξ + η Z                                   (eq. 10)
```

X and Ẋ are m × n data matrices of states and their time derivatives; Θ(X) is the m × p library of candidate functions (constants, polynomials, trigonometric terms); Z is i.i.d. Gaussian and η the noise magnitude. The paper states "m ≫ p since there are more time samples of data than there are candidate nonlinear functions". The algorithm it actually uses is sequential thresholded least squares: least-squares solve, zero all coefficients smaller than a cutoff λ, re-solve on the survivors, repeat to convergence. The paper also says it "may still be necessary to filter the data X and derivative Ẋ" depending on noise. Ẋ is usually estimated numerically from X — the root of the noise sensitivity.

**Symbolic regression (PySR, AI Feynman)** [EQ-paraphrased; generic statement of the problem, not either paper's formula]

```
f* = argmin_{f in expression space E}   Σ_i ℓ( y_i, f(x_i) )  +  λ · complexity(f)
```

PySR searches E by evolutionary methods and reports a Pareto front of accuracy against complexity; AI Feynman reduces the problem recursively using detected symmetry, separability and dimensional analysis.

**Granger causality (Granger 1969)** [EQ-recalled as the standard textbook VAR form; Granger's original statement is in terms of prediction-error variances]

```
Definition:  X causes Y  if   σ²( Y | U ) < σ²( Y | U − X )
             (U = all information to t−1; U − X = the same without past X)

Bivariate test:  y_t = c + Σ_{l=1..p} a_l y_{t−l} + Σ_{l=1..p} b_l x_{t−l} + e_t
                 H0: b_1 = ... = b_p = 0
```

**PCMCI (Runge et al. 2019)** [EQ-as-published, from the arXiv preprint arXiv:1702.07007, eq. (1); the Science Advances numbering was not seen] — [arXiv PDF](https://arxiv.org/pdf/1702.07007)

Stage 1 (PC_1 condition selection) estimates a parent set P̂(X^j_t) for each variable. Stage 2 tests whether X^i_{t−τ} → X^j_t with the momentary conditional independence test:

```
MCI:   X^i_{t−τ}  ⫫  X^j_t   |   P̂(X^j_t) \ {X^i_{t−τ}},   P̂(X^i_{t−τ})          (eq. 1)
```

"Thus, MCI conditions on both the parents of X^j_t and X^i_{t−τ}." Read in the full text: the abstract frames the method for "sample sizes of a few hundreds or more"; the linear numerical experiments use T = 150, and at that length the paper reports that for a competing method "some links between strongly autocorrelated variables have a detection rate of just 60%" even with N = 5 variables; the nonlinear experiments use T = 250 and T = 500.

### Inferences
- A quarterly credit series since 1990 has roughly 145 observations and perhaps three to four cycles. That is at the very bottom of the range the PCMCI paper tests (T = 150 in its linear experiments, on stationary synthetic data with no hidden drivers), and real credit data add strong autocorrelation, structural breaks and obvious hidden common drivers.
- SINDy's own stated regime is m ≫ p (many more time samples than candidate terms). With ~145 quarterly rows and even a modest polynomial library across a dozen state variables, p is of the same order as m.
- For SINDy the binding problem is Ẋ: differencing a noisy quarterly series gives a regression target that is mostly noise, and with p library terms and ~145 rows the sparse solution is not unique.
- Discovery tools may still be useful as a *diagnostic* (does an unconstrained search contradict an imposed sign or lag?), but the literature gives no grounds for using them to choose the structure.

### Gaps
- Searched and found nothing: a published benchmark of SINDy, symbolic regression or PCMCI on actual macroeconomic or credit-performance series with honest out-of-sample results (one search each on SINDy-in-economics and PCMCI limits).
- Not searched: LLM-based equation discovery; graph-based SVAR identification (Swanson and Granger; Demiralp and Hoover).

## 3. System dynamics calibration, uncertainty, and SD combined with ML or LLMs

### Takeaway
System dynamics has a recognised methods canon for calibrating stock-flow models to data and for probabilistic use (maximum likelihood, Kalman filtering, MCMC, bootstrapping), but the field's own 2021 assessment is that uptake of Bayesian methods has been limited. Recent SD-plus-AI work is mostly LLMs drafting causal loop diagrams from text, plus a few papers that extract or learn stock-flow structure with SINDy or neural ODEs.

### Cited Findings
- Rahmandad, Oliva and Osgood (eds.) (2015), "Analytical Methods for Dynamic Modelers", MIT Press, ISBN 9780262029490. Edited volume on parameter estimation from quantitative data, linking structure to behaviour, and optimisation; 21 contributors including Sterman and Barlas. [S] — [MIT Press Bookstore listing](https://mitpressbookstore.mit.edu/book/9780262029490); [JASSS review](https://jasss.soc.surrey.ac.uk/20/3/reviews/5.html)
- Andrade and Duggan (2021), "A Bayesian approach to calibrate system dynamics models using Hamiltonian Monte Carlo", System Dynamics Review 37(4), 283-309. Proposes HMC for SD calibration within a Bayesian workflow, demonstrated on an SEIR model; notes limited uptake of such methods in the SD field. [S] — [RePEc record](https://econpapers.repec.org/RePEc:bla:sysdyn:v:37:y:2021:i:4:p:283-309); [Zenodo copy](https://zenodo.org/record/8215294)
- Oliva (2003), "Model calibration as a testing strategy for system dynamics models", European Journal of Operational Research 151(3), 552-568. Treats calibration as a test of the dynamic hypothesis and argues for partial-model calibration to avoid compensating errors. [M] — [DOI](https://doi.org/10.1016/S0377-2217(02)00622-7)
- Hosseinichimeh, Majumdar, Williams and Ghaffarzadegan (2024), "From text to map: a system dynamics bot for constructing causal loop diagrams", System Dynamics Review 40(3), e1782 (author list partly from memory). A GPT-4-based bot identified about 60% of the links found by three human modellers. [S] — [RePEc record](https://ideas.repec.org/a/bla/sysdyn/v40y2024i3ne1782.html); [VTechWorks](https://vtechworks.lib.vt.edu/items/fc730454-1744-4c85-9adc-57a61b223d52)
- Liu and Keith (2025), "Leveraging Large Language Models for Automated Causal Loop Diagram Generation: Enhancing System Dynamics Modeling through Curated Prompting Techniques", arXiv:2503.21798. Tests LLM prompting approaches for turning a written dynamic hypothesis into a causal loop diagram; the text reports cases where variables were identified correctly but link polarities or loops contained inaccuracies. (A related 2024 conference abstract by the same line of work is titled "The Transformative Potential of Large Language Models for System Dynamics Modeling".) [F for the arXiv paper, S for the conference abstract] — [arXiv PDF](https://arxiv.org/pdf/2503.21798); [ISDC 2024 abstract](https://proceedings.systemdynamics.org/2024/abstracts/1229.html)
- A 2025 preprint (arXiv:2503.15580) argues AI-generated causal maps need evaluation for technical correctness, and warns lower barriers could lower model quality. [S] — [arXiv PDF](https://web3.arxiv.org/pdf/2503.15580)
- A 2025 article in Systems (MDPI) 13(9), 784 (attributed by search to Reinholtz et al.; not confirmed) proposes an iterative human-in-the-loop workflow for LLM-assisted causal loop diagrams. [S] — [MDPI](https://mdpi.com/2079-8954/13/9/784)
- ISDC 2019 paper "Combining machine learning and stocks to automatically generate structure" (author not confirmed). Building stock variables explicitly into a modified perceptron lets a neural net capture structure needed to reproduce dynamics. [S] — [ISDC 2019 abstract](https://proceedings.systemdynamics.org/2019/proceed/abstracts/2143.html)
- ISDC 2026 paper P1226 (title and authors not confirmed). Per the snippet, derives system structure from observed behaviour by building net-flow equations one stock at a time, then calibrating. [S] — [ISDC 2026 PDF](https://proceedings.systemdynamics.org/2026/papers/P1226.pdf)
- Carli, Clement, Mårtensson, Pernestål and Barreau (2026), "Hybrid System Identification of Electric Freight Transition Dynamics via SINDy and Neural ODEs", arXiv:2605.30990. Takes an existing Vensim system dynamics model of electric freight adoption and charging infrastructure, and extracts a continuous-time grey-box surrogate: SINDy identifies the dominant terms "under causal coupling constraints" and a neural residual captures the rest. Trained by multiple shooting over a 40-year horizon; reproduces training trajectories with normalised RMSE below 4%. The data are simulations of the SD model, not real observations. [F] — [arXiv PDF](https://arxiv.org/pdf/2605.30990)

### Core formulations

**Generic stock-flow form** [EQ-recalled as the standard textbook form (Forrester; Sterman 2000) — the textbook itself was not opened or linked this session, see Gaps]

```
Continuous:   dS(t)/dt = Inflow(t) − Outflow(t)
              S(t) = S(t_0) + ∫_{t_0}^{t} [ Inflow(s) − Outflow(s) ] ds

Discrete (Euler, step Δt — the difference-equation form actually simulated):
              S_{t+Δt} = S_t + Δt · [ Inflow_t − Outflow_t ]

Flows as functions of stocks, auxiliaries and parameters:
              Inflow_t, Outflow_t = g( S_t, A_t, Z_t ; θ ),    A_t = a( S_t, Z_t ; θ )
```

Two building blocks that carry the "speeds" (time constants τ) and "strengths" (gains, elasticities):

```
Goal-seeking adjustment (first-order negative feedback):
              dS/dt = ( S* − S ) / τ

First-order material delay (outflow lags inflow by mean τ):
              dS/dt = In(t) − S(t)/τ,      Out(t) = S(t)/τ

Multiplicative nonlinear effect (table function f, f(1) = 1):
              Rate = NormalRate · f( X / X_ref )
```

Higher-order delays are cascades of first-order delays (order n, each with time constant τ/n).

A published example of exactly these building blocks, with τ and α as the calibratable speed and strength, is BULL-ODE's inventory loop (section 1, eqs. 1-2 as published).

**SD model turned into a grey-box SINDy-plus-neural-ODE surrogate (Carli et al. 2026)** [EQ-as-published, arXiv:2605.30990 eqs. (4), (5), (7); eq. (5) is partly garbled in extraction and I give only its structure] — [arXiv PDF](https://arxiv.org/pdf/2605.30990)

```
ẋ(t) ≈ Θ(x, u) Ξ                                         (eq. 4;  Ξ ∈ R^{p×n} sparse)
loss = [ trajectory data loss over sectors and shooting segments ] + λ ‖Ξ‖_1     (eq. 5, structure only)
ẋ(t) = Θ(x, u) Ξ  +  f_res(x, u; φ)                      (eq. 7)
        "Fixed Physics"   "Neural Residual"
```

The sparsity pattern of Ξ is restricted by the SD model's known causal couplings between sectors; training is phased (sparse part first, residual second). This is discovery applied to a simulator's output to obtain analysable equations — the reverse direction from calibrating a simulator to data.

**Bayesian calibration of an SD model (the Andrade-Duggan workflow)** [EQ-paraphrased from the paper's abstract-level description; the specific measurement model they use is not verified] — [RePEc record](https://econpapers.repec.org/RePEc:bla:sysdyn:v:37:y:2021:i:4:p:283-309)

```
Process (deterministic simulator):   x_t(θ)  solves the stock-flow equations given θ, x_0
Measurement model:                   y_t ~ p( y_t | h(x_t(θ)), φ )
   Gaussian example:                 y_t = h(x_t(θ)) + ε_t,   ε_t ~ N(0, σ²)
   (count data such as epidemic incidence would use a Poisson or negative binomial instead)

Likelihood:                          L(θ, φ) = Π_{t=1..T} p( y_t | h(x_t(θ)), φ )
Posterior:                           p(θ, φ | y_{1:T})  ∝  p(θ) p(φ) · L(θ, φ)
```

HMC samples the posterior using gradients of log p with respect to θ obtained by differentiating through the ODE/difference-equation solver.

**Scenario distribution from a calibrated model** [EQ-paraphrased; standard posterior predictive]

```
p( y_{T+1:T+H} | y_{1:T} ) = ∫ p( y_{T+1:T+H} | θ, φ, x_T ) · p( θ, φ | y_{1:T} ) dθ dφ
```

In practice: draw (θ, φ) from the posterior, simulate forward with fresh shocks, repeat. The scenario set is the collection of simulated paths.

**State-space form for Kalman-type filtering (process noise added)** [EQ-recalled as the standard form; I could not confirm which chapters of Rahmandad-Oliva-Osgood present it]

```
x_{t+1} = F(x_t, θ) + w_t,     w_t ~ N(0, Q)
y_t     = H(x_t, θ) + v_t,     v_t ~ N(0, R)
```

Linear F, H give the Kalman filter and an exact likelihood via the prediction-error decomposition; nonlinear cases use extended/unscented Kalman or particle filters.

### Inferences
- The SD-plus-LLM literature found here uses the LLM at the *structure-drafting* stage. I found nothing in which an LLM or ML model is part of the calibrated simulator's uncertainty quantification.
- Oliva's partial-model calibration is directly relevant to thin data: each link is estimated against its own measured inputs and outputs, reducing how many parameters any one series must pin down.
- "Structure fixed by theory, parameters by Bayesian fitting, output a posterior predictive distribution" is exactly the Andrade-Duggan workflow. The demonstrations found are epidemiological, not financial.

### Gaps
- Recalled from memory, no link verified: Sterman (2000), "Business Dynamics: Systems Thinking and Modeling for a Complex World", McGraw-Hill; Barlas (1996), "Formal aspects of model validity and validation in system dynamics", System Dynamics Review 12(3), 183-210; Dogan (2007), "Bootstrapping for confidence interval estimation and hypothesis testing for parameters of system dynamics models", System Dynamics Review 23(4); Osgood and Liu on MCMC and particle filtering for SD models.
- Could not confirm chapter-level contents of "Analytical Methods for Dynamic Modelers", nor the exact likelihood used by Andrade and Duggan.
- Searched and found nothing: an SD paper that calibrates a financial-market stock-flow model with a full Bayesian posterior and reports out-of-sample density forecasts (one search; SD Review archives not browsed).

## 4. Economics and finance precedents: which impose causal structure and which are purely statistical

### Takeaway
Economics already has several "theory-constrained scenario generators": sign-restricted structural VARs, Bayesian DSGE models, semi-structural stress-test models and agent-based models now calibrated with simulation-based inference. Actuarial economic scenario generators and the newer GAN-type generators are statistical: they impose ordering or distributional shape, not causal feedback.

### Cited Findings
**Structural or theory-constrained**
- Uhlig (2005), "What are the effects of monetary policy on output? Results from an agnostic identification procedure", Journal of Monetary Economics 52(2), 381-419. Sign restrictions: theory fixes only signs of responses; data determine magnitudes and timing. [M] — [DOI](https://doi.org/10.1016/j.jmoneco.2004.05.007)
- Baumeister and Hamilton (2015), "Sign Restrictions, Structural Vector Autoregressions, and Useful Prior Information", Econometrica 83(5), 1963-1999. Sign-restricted SVARs are set-identified and the prior continues to drive results even in large samples. [M] — [DOI](https://doi.org/10.3982/ECTA12356)
- Antolin-Diaz, Petrella and Rubio-Ramirez (2021), "Structural scenario analysis with SVARs", Journal of Monetary Economics 117, 798-815. Unified framework for conditional forecasts and structural scenarios, linked to entropic tilting, with a plausibility metric; applied to forward guidance and to stress-testing bank profitability. [S] — [RePEc record](https://econpapers.repec.org/RePEc:eee:moneco:v:117:y:2021:i:c:p:798-815); [Warwick open copy](https://wrap.warwick.ac.uk/id/eprint/136912)
- Smets and Wouters (2007), "Shocks and Frictions in US Business Cycles: A Bayesian DSGE Approach", American Economic Review 97(3), 586-606. [M] — [DOI](https://doi.org/10.1257/aer.97.3.586)
- An and Schorfheide (2007), "Bayesian Analysis of DSGE Models", Econometric Reviews 26(2-4), 113-172. [M] — [DOI](https://doi.org/10.1080/07474930701220071)
- Del Negro and Schorfheide (2004), "Priors from General Equilibrium Models for VARs", International Economic Review 45(2), 643-673. A theory model as prior for a statistical model, with a hyperparameter for how tightly theory binds. [M] — [DOI](https://doi.org/10.1111/j.1468-2354.2004.00139.x)
- Aikman, Angotti and Budnik (2024), ECB Working Paper 2941. Uses the semi-structural macro-micro BEAST model, which permits stochastic simulation of macro-financial scenarios. [S] — [ECB WP 2941](https://ECB.eu/pub/pdf/scpwps/ecb.wp2941~28e2ec1e42.en.pdf)
- Poledna, Miess, Hommes and Rabitsch (2023), "Economic forecasting with an agent-based model", European Economic Review 151. An ABM calibrated to Austria that competes with VAR and DSGE benchmarks out of sample. [S] — [IIASA repository](https://pure.iiasa.ac.at/18339)
- Dyer, Cannon, Farmer and Schmon (2024), "Black-box Bayesian inference for economic agent-based models", Journal of Economic Dynamics and Control 161. Neural posterior estimation and neural density ratio estimation give state-of-the-art inference for economic simulators; code sbi4abm. [S] — [arXiv:2202.00625](https://arxiv.org/pdf/2202.00625); [Oxford repository](https://ora.ox.ac.uk/objects/uuid:957f169d-f93f-41e5-9ed0-ed68b1ecd0f5/files/r3t945r97c)
- "Forecasting Macroeconomic Dynamics using a Calibrated Data-Driven Agent-based Model" (arXiv:2409.18760, 2024; authors not confirmed). [S] — [arXiv PDF](https://arxiv.org/pdf/2409.18760)
- A simulation-based deep-learning Bayesian procedure for macro models (arXiv:2312.05440; search names the author as Fengler, not confirmed) reports better and faster posteriors on Smets-Wouters 2007 than Metropolis-Hastings. [S] — [arXiv HTML](https://arxiv.org/html/2312.05440v2)
- Baptista, Farmer, Hinterschweiger, Low, Tang and Uluc (2016), "Macroprudential policy in an agent-based model of the UK housing market", Bank of England Staff Working Paper 619. [S] — [Bank of England](https://www.bankofengland.co.uk/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market)

**Statistical (no causal feedback imposed)**
- Wilkie (1986), "A stochastic investment model for actuarial use", Transactions of the Faculty of Actuaries. Cascade: inflation drives dividends, yields and interest rates through linked autoregressions. [S] — [Wikipedia summary](https://en.wikipedia.org/wiki/Wilkie_investment_model); [Institute and Faculty of Actuaries report on the Wilkie model](https://www.actuaries.org.uk/system/files/documents/pdf/0173-0228.pdf)
- Ahlgrim, D'Arcy and Gorvett, "A Comparison of Actuarial Financial Scenario Generators" (Casualty Actuarial Society; year of this version not confirmed). [S] — [CAS PDF](https://www.casact.org/sites/default/files/2021-07/Financial-Scenario-Generators-Ahlgrim-Darcy-Gorvett.pdf)
- Pedersen, Campbell, Christiansen, Griffin and co-authors (Conning) (2016), "Economic Scenario Generators: A Practical Guide", Society of Actuaries. [S] — [SOA report page](https://www.SOA.org/research-reports/2016/2016-economic-scenario-generators)
- Hamilton (1989), "A New Approach to the Economic Analysis of Nonstationary Time Series and the Business Cycle", Econometrica 57(2), 357-384. [M] — [DOI](https://doi.org/10.2307/1912559)
- Hardy (2001), "A Regime-Switching Model of Long-Term Stock Returns", North American Actuarial Journal 5(2), 41-53. [M] — [DOI](https://doi.org/10.1080/10920277.2001.10595984)
- Flaig and Junike (2022), "Scenario generation for market risk models using generative neural networks", Risks. A GAN-based ESG scaled to a full insurer internal market-risk model at the one-year Solvency II horizon; results reported as similar to regulator-approved internal models; proposes nearest-neighbour validation measures and a memorisation test. [S] — [arXiv:2109.10072](https://arxiv.org/abs/2109.10072v5)
- Wiese, Knobloch, Korn and Kretschmer (2020), "Quant GANs: deep generation of financial time series", Quantitative Finance 20(9), 1419-1440. [M] — [arXiv:1907.06673](https://arxiv.org/abs/1907.06673)
- ECB Working Paper 3270 (2026; authors not confirmed), the MuSE framework: a financial stress index from copula-based shocks, then macro dynamics simulated conditional on them in a large multi-country Bayesian VAR. [S] — [RePEc record](https://ideas.repec.org/p/ecb/ecbwps/20263270.html)
- De Nederlandsche Bank Working Paper 860 (authors and title not confirmed): many scenarios sampled from an interacted VAR with exogenous conditioning variables. [S] — [DNB PDF](https://www.dnb.nl/media/qmxlfmfi/working_paper_no-860.pdf)
- "LLM-Generated Counterfactual Stress Scenarios for Portfolio Risk Simulation via Hybrid Prompt-RAG Pipeline" (arXiv:2512.07867, 2025; authors not confirmed). [S] — [arXiv HTML](https://arxiv.org/html/2512.07867v1)

### Core formulations

**Structural VAR with sign restrictions (Uhlig 2005; Rubio-Ramirez, Waggoner, Zha 2010)** [EQ-recalled as the standard form] — [DOI](https://doi.org/10.1016/j.jmoneco.2004.05.007)

```
Structural form:   A_0 y_t = c + Σ_{l=1..p} A_l y_{t−l} + ε_t,     ε_t ~ N(0, I)
Reduced form:      y_t = b + Σ_{l=1..p} B_l y_{t−l} + u_t,          u_t = A_0^{-1} ε_t,   E[u u'] = Σ = A_0^{-1} A_0^{-1}'

Identification:    A_0^{-1} = P Q,   P = chol(Σ),   Q orthogonal (Q Q' = I)
                   keep draws of Q for which the impulse responses satisfy the theory-given signs
                   over the stated horizons
```

Theory supplies only signs (and possibly zeros); every Q that passes is retained, so the model is set-identified.

**Conditional / structural scenario (Antolin-Diaz, Petrella, Rubio-Ramirez 2021)** [EQ-paraphrased from the abstract; their notation not verified] — [RePEc record](https://econpapers.repec.org/RePEc:eee:moneco:v:117:y:2021:i:c:p:798-815)

```
Stack the forecast path:   y_{T+1:T+h} = b_{T+1:T+h} + M' ε_{T+1:T+h}     (M built from impulse responses)
Scenario = linear restrictions on the path and/or on which structural shocks may deviate:
           C y_{T+1:T+h} ~ N( f, Ω_f )      and      Ξ ε_{T+1:T+h} ~ N( g, Ω_g )
Result   = the Gaussian distribution of y_{T+1:T+h} conditional on those restrictions.
```

**Bayesian DSGE (An and Schorfheide 2007)** [EQ-recalled as the standard state-space form] — [DOI](https://doi.org/10.1080/07474930701220071)

```
Linearised rational-expectations solution (transition):   s_t = T(θ) s_{t−1} + R(θ) ε_t,   ε_t ~ N(0, Q(θ))
Measurement:                                               y_t = D(θ) + Z(θ) s_t (+ measurement error)
Likelihood p(Y | θ) from the Kalman filter;   posterior   p(θ | Y) ∝ p(Y | θ) p(θ)
```

All cross-equation structure is in T(θ), R(θ), Z(θ); data only inform the low-dimensional θ, with informative priors. This is the closest formal analogue in economics to "structure from theory, data for speeds and strengths".

**DSGE-VAR prior (Del Negro and Schorfheide 2004)** [EQ-paraphrased; the idea, not their exact expression] — [DOI](https://doi.org/10.1111/j.1468-2354.2004.00139.x)

```
Prior for VAR coefficients = what would be estimated from λ·T artificial observations simulated from the DSGE model.
λ → ∞ : theory restrictions imposed exactly;    λ → 0 : unrestricted VAR.
```

**Wilkie cascade, inflation equation (Wilkie 1986)** [EQ-recalled; parameter names as I remember them from the Wilkie model literature] — [IFoA report](https://www.actuaries.org.uk/system/files/documents/pdf/0173-0228.pdf)

```
I(t) = QMU + QA · ( I(t−1) − QMU ) + QSD · QZ(t),      QZ(t) ~ iid N(0, 1)
```

I(t) is the force of inflation, an AR(1) about its mean. Dividend yield, dividend growth and long-bond yield equations then take I(t) and their own lags as inputs, in a fixed one-way order. I do not reproduce the downstream equations because I do not remember them reliably.

**Regime-switching lognormal (Hardy 2001)** [EQ-recalled] — [DOI](https://doi.org/10.1080/10920277.2001.10595984)

```
log( S_{t+1} / S_t ) | ρ_t  ~  N( μ_{ρ_t}, σ²_{ρ_t} ),      ρ_t in {1, ..., K}
P( ρ_{t+1} = j | ρ_t = i ) = p_{ij}
```

**GAN objective underlying learned ESGs** [EQ-as-published in Wiese et al., "Quant GANs", arXiv:1907.06673 section 4 (unnumbered display, called "the GAN objective"); the Flaig-Junike paper's variant was not checked] — [arXiv PDF](https://arxiv.org/pdf/1907.06673)

```
L(θ, η) := E[ log( d_η(X) ) ] + E[ log( 1 − d_η( g_θ(Z) ) ) ]
min_{θ ∈ Θ^(g)}  max_{η ∈ Θ^(d)}  L(θ, η)
```

g_θ is the generator mapping noise Z to synthetic paths, d_η the discriminator, X real data. Nothing in the objective encodes causal direction or feedback.

**Neural posterior estimation for economic simulators (Dyer, Cannon, Farmer, Schmon 2024)** [EQ-as-published, arXiv:2202.00625 eq. (21)] — [arXiv PDF](https://arxiv.org/pdf/2202.00625)

```
φ̂ = argmax_{φ ∈ Φ}  Σ_{r=1..R}  log q_φ( θ^(r) | x^(r) ),      ( x^(r), θ^(r) ) ~ iid p(x, θ)        (eq. 21)
```

q_φ is a conditional normalising flow; (x, θ) pairs are drawn by sampling θ from the prior and running the simulator. The paper notes this learns "a single conditional density estimator for the posterior density function across data x" (amortisation). This is the inference route for a feedback simulator whose likelihood is not available in closed form.

### Inferences
- Classification by what is imposed. Causal feedback structure: DSGE, semi-structural models (BEAST), ABMs, system dynamics. Partial causal restrictions (signs, zeros): structural VARs. Ordering only: cascade ESGs. Nothing causal: regime-switching ESGs, copula-plus-VAR generators, GANs, LLM narrative scenarios.
- The closest economics analogue is Bayesian DSGE estimation, with one substantive difference: DSGE structure comes from optimisation and market clearing, whereas an SD-style model uses behavioural adjustment equations with explicit delays and allows persistent disequilibrium. The ABM-plus-SBI line is the closest in inferential method.
- Baumeister and Hamilton's result carries over directly: when data only set-identify parameters, the posterior scenario distribution is partly the prior, and that should be reported.

### Gaps
- Searched and found nothing: a central bank working paper using diffusion models or normalising flows for macro-financial scenario generation (one search; central bank sites not browsed directly).
- Not searched: conditional GANs for stress scenarios in the bank-risk literature, TimeGAN, diffusion models for financial time series.
- Recalled, not verified: Rubio-Ramirez, Waggoner and Zha (2010), "Structural Vector Autoregressions: Theory of Identification and Algorithms for Inference", Review of Economic Studies 77(2); Hibbert, Mowbray and Turnbull (2001), "A stochastic asset model and calibration for long-term financial planning purposes"; Goodfellow et al. (2014), "Generative Adversarial Nets", NeurIPS.
- No equations are given for BEAST, the ABMs or MuSE: I could not see them and they are too large to state from memory.

## 5. Real estate precedent: stock-flow models and how they have been estimated and used

### Takeaway
Real estate is the clearest precedent for the project's logic: a small set of theory-given stock-flow equations (demand, rent adjustment, capitalisation, construction with a delivery lag, depreciation) generates endogenous cycles, and the econometric literature estimates the adjustment speeds equation by equation. What I did not find is this structure estimated as a full Bayesian system and used to produce a scenario distribution.

### Cited Findings
- DiPasquale and Wheaton (1992), "The Markets for Real Estate Assets and Space: A Conceptual Framework", Real Estate Economics (AREUEA Journal) 20(2), 181-198. The four-quadrant model linking the space market and the asset market. [S] — [RePEc record](https://econpapers.repec.org/RePEc:bla:reesec:v:20:y:1992:i:2:p:181-198)
- Wheaton (1999), "Real Estate 'Cycles': Some Fundamentals", Real Estate Economics 27(2), 209-230. Stock-flow model in which expectations, development lag, durability and elasticities vary; forward-looking agents give stability, myopic behaviour gives oscillation. [S] — [RePEc record](https://econpapers.repec.org/RePEc:bla:reesec:v:27:y:1999:i:2:p:209-230)
- Hendershott, MacGregor and Tse (2002), "Estimation of the Rental Adjustment Process", Real Estate Economics 30(2), 165-183. Re-estimates the long-standing rent-adjustment equations under alternative formulations and raises econometric concerns; an error-correction form addresses unit roots and cointegration. [S] — [RePEc record](https://econpapers.repec.org/RePEc:bla:reesec:v:30:y:2002:i:2:p:165-183); [NBER WP 7912](https://www.nber.org/papers/w7912)
- Kummerow (1999), "A System Dynamics Model of Cyclical Office Oversupply", Journal of Real Estate Research 18(1), 233-255. Lag and adjustment parameters resembling real office markets generate explosive cycles; changing the information structure would reduce deviations from equilibrium. [S] — [RePEc record](https://econpapers.repec.org/RePEc:jre:issued:v:18:n:1:1999:p:233-255)
- Özbaş, Özgün and Barlas (2014), "Modeling and Simulation of the Endogenous Dynamics of Housing Market Cycles", JASSS 17(1), 19. SD model of structural sources of housing cycles from the construction-company perspective, extending a 2007 Istanbul model in which perception and construction delays produce strong oscillation. [S] — [JASSS](https://www.jasss.org/17/1/19.html); [2007 ISDC paper](https://proceedings.systemdynamics.org/2007/proceed/papers/BARLA342.pdf)
- Mukerji and Saeed (2011), "Likely Causes of the US Housing Market Crisis: A System Dynamics Investigation", International System Dynamics Conference; a related article appears in Systems (MDPI) 3(4). [S] — [ISDC 2011 abstract](https://proceedings.systemdynamics.org/2011/proceed/abstracts/1419.html); [MDPI Systems 3(4), 378](https://mdpi.com/2079-8954/3/4/378)
- An, Subramanian and King (2009), "On Modeling Some Essential Dynamics of the Subprime Mortgage Crisis", IBM Research report and ISDC 2009. Forrester-style stock-flow model with banking, housing and macro subsystems. [S] — [ISDC 2009 abstract](https://proceedings.systemdynamics.org/2009/proceed/abstracts/1232.html); [IBM report](https://dominoweb.draco.res.ibm.com/reports/rc24771.pdf)
- Geanakoplos, Axtell, Farmer, Howitt and co-authors (2012), "Getting at Systemic Risk via an Agent-Based Model of the Housing Market", American Economic Review P&P 102(3), 53-58. Built from Washington DC data; attributes the 1997-2007 boom and bust mainly to leverage. [S] — [AER record](https://econpapers.repec.org/RePEc:aea:aecrev:v:102:y:2012:i:3:p:53-58); [Cowles DP 1852](https://cowles.yale.edu/sites/default/files/2022-08/d1852.pdf)
- A 2017 System Dynamics Society paper on the Stuttgart real estate market builds on DiPasquale-Wheaton and finds the cycle arises endogenously (title and authors not confirmed). [S] — [Albany archive](https://archives.albany.edu/description/catalog/ua435aspace_a19f32507a80a9344e8289eebcfaa645)

### Core formulations

**DiPasquale-Wheaton four-quadrant model (1992)** [EQ-recalled; the four relations as I remember them from the paper and the 1996 textbook, equation numbers not seen] — [RePEc record](https://econpapers.repec.org/RePEc:bla:reesec:v:20:y:1992:i:2:p:181-198)

```
(Q1, space market — rent determination):      D(R, Economy) = S
(Q2, asset market — valuation):               P = R / i
(Q3, asset market — construction):            P = f(C)          f = replacement cost, increasing in C
(Q4, space market — stock adjustment):        ΔS = C − δ S,     long-run:  S = C / δ
```

R = rent per unit of space, S = stock of space, P = asset price, i = capitalisation rate (taken as given from capital markets), C = construction flow, δ = depreciation rate. The published model is a comparative-static equilibrium: the four relations hold simultaneously and the paper traces how shocks to demand, i, or construction cost move the equilibrium. It contains no explicit dynamics.

**Wheaton (1999) dynamic stock-flow model** [EQ-paraphrased from the abstract-level description. Wheaton's exact functional forms and notation were not seen; the constant-elasticity forms below are my formalisation and must not be attributed to him without checking] — [RePEc record](https://econpapers.repec.org/RePEc:bla:reesec:v:27:y:1999:i:2:p:209-230)

```
Demand for space (elasticity β_1, driven by employment E):     D_t = α_1 E_t R_t^{−β_1}
Market clearing rent (D_t = S_t):                              R_t = ( α_1 E_t / S_t )^{1/β_1}
Stock with depreciation δ and delivery lag n:                  S_t = (1 − δ) S_{t−1} + C_{t−n}
Construction starts respond to asset price (elasticity β_2):   C_t = α_2 P_t^{β_2}   (scaled by market size)
Asset price under myopic expectations:                         P_t = R_t / r
Asset price under rational expectations:                       P_t = Σ_{k≥n} R^e_{t+k} / (1 + r)^k   (rents at delivery, discounted)
```

Substituting gives a single nonlinear difference equation in S of order n. The result reported in the abstract: with myopic pricing, oscillation appears when supply is more elastic than demand and the lag is long or durability low; with forward-looking pricing the system is stable.

**Rental adjustment equation (the literature Hendershott, MacGregor and Tse re-estimate)** [EQ-recalled as the standard forms in this literature; which variants appear in the 2002 paper, and its notation, not verified] — [RePEc record](https://econpapers.repec.org/RePEc:bla:reesec:v:30:y:2002:i:2:p:165-183)

```
Classic vacancy-gap form:            ΔR_t / R_{t−1} = λ ( v* − v_{t−1} )
Hendershott's extension (adds a      ΔR_t / R_{t−1} = λ ( v* − v_{t−1} ) + β ( R*_t − R_{t−1} )
pull toward equilibrium rent R*):
Error-correction form:               long run:   ln R_t = γ_0 + γ_1 ln D_t + γ_2 ln S_t + u_t
                                     short run:  Δ ln R_t = a_0 + a_1 Δ ln D_t + a_2 Δ ln S_t + a_3 u_{t−1} + e_t
```

v = vacancy rate, v* = natural vacancy rate, λ and β = adjustment speeds, a_3 < 0 = speed of error correction. These λ, β and a_3 are exactly "speeds" estimated from data given a theory-fixed form.

**System dynamics office model (Kummerow 1999)** [EQ-paraphrased from the abstract; his equations were not seen. This is a generic rendering of the loop he describes]

```
Supply_{t+1} = Supply_t + Completions_t − Demolitions_t
Completions_t = Starts_{t−L}                               (construction lag L)
Starts_t = k · max( 0, DesiredSupply_t − Supply_t − Pipeline_t·w )     (w = weight developers give the pipeline)
DesiredSupply_t = Demand^e_t · (1 + v*)
```

The abstract's finding is that realistic lags and adjustment gains make this loop explosive, and that better information about the pipeline (w closer to 1) damps it.

### Inferences
- Two communities reached the same structure: real estate economists estimate single adjustment equations by regression or error-correction; system dynamicists simulate the full loop but mostly calibrate by hand or to behaviour patterns. The join — full-system Bayesian estimation with a posterior predictive scenario distribution — is what I did not find.
- Kummerow's explosive-cycle finding is a practical warning: an estimated feedback model can be dynamically unstable inside its posterior, so stability constraints on the prior may be needed.
- The auto market maps onto the same template with different stocks (vehicle fleet and used inventory in place of space; loan balances in place of mortgages; lease returns and repossessions as flows into used supply), with much shorter delivery lags and faster depreciation. The DiPasquale-Wheaton Q2 relation P = R/i has a direct analogue in pricing a used vehicle off its service flow and financing cost.

### Gaps
- Recalled, not verified: Wheaton (1987), "The Cyclic Behavior of the National Office Market", AREUEA Journal 15(4), 281-299; DiPasquale and Wheaton (1996), "Urban Economics and Real Estate Markets", Prentice Hall; Hendershott, Lizieri and Matysiak (1999), "The Workings of the London Office Market", Real Estate Economics 27(2), 365-387; Wheaton, Torto and Evans (1997) on the London office market. These most directly document estimation and forecasting use.
- The Wheaton (1999) equations above are my reconstruction. The original must be opened before any equation is attributed to the paper.
- Could not determine from snippets whether the SD real estate models were statistically estimated or validated out of sample.
- Not searched: stock-flow or durable-goods equilibrium models of the vehicle market.

## 6. Applications to credit risk and securitized products

### Takeaway
I found no published work using a structural feedback, system dynamics, hybrid or neurosymbolic simulator to generate correlated default and loss scenarios for a loan pool or an ABS deal. The standard is reduced-form: a latent common factor (Vasicek, Gaussian copula, CreditMetrics), observable macro factors fed through regression "satellite" models, or rating-agency multiples of a base-case loss. The nearest structural neighbours are housing and mortgage agent-based models and bank-system fire-sale models, which stop short of pool-level cash flows.

### Cited Findings
**Standard alternatives (for contrast)**
- Li (2000), "On Default Correlation: A Copula Function Approach", Journal of Fixed Income 9(4), 43-54. Gaussian copula for joint default times; shows the CreditMetrics asset-correlation approach is equivalent to a normal copula. [S] — [SSRN](https://papers.ssrn.com/abstract=189908)
- Gupton, Finger and Bhatia (1997), "CreditMetrics — Technical Document", J.P. Morgan, 2 April 1997. [S] — [MSCI-hosted PDF](https://www.msci.com/resources/technical_documentation/CMTD1.pdf)
- Gordy (2003), "A risk-factor model foundation for ratings-based bank capital rules", Journal of Financial Intermediation 12(3), 199-232. Formalises the asymptotic single-risk-factor model behind Basel capital formulas. [M] — [DOI](https://doi.org/10.1016/S1042-9573(03)00040-8)
- Wilson (1997), "Portfolio credit risk" (I and II), Risk magazine: CreditPortfolioView, in which macro variables drive default rates. Confirmed only indirectly via Pesaran et al., who describe it as the exception among portfolio models. [S] — [Pesaran et al. working paper](https://cesifo.org/DocDL/cesifo_wp995.pdf)
- Pesaran, Schuermann, Treutler and Weiner (2006), "Macroeconomic Dynamics and Credit Risk: A Global Perspective", Journal of Money, Credit and Banking 38(5), 1211-1261. Links portfolio asset-value changes to a global VAR so conditional loss distributions respond to macro shocks. [S] — [RePEc record](https://econpapers.repec.org/RePEc:mcb:jmoncb:v:38:y:2006:i:5:p:1211-1261)
- Duffie, Eckner, Horel and Saita (2009), "Frailty Correlated Default", Journal of Finance 64(5), 2089-2123. Observable covariates understate default clustering; adds an unobserved time-varying common factor. [S] — [RePEc record](https://econpapers.repec.org/RePEc:bla:jfinan:v:64:y:2009:i:5:p:2089-2123)
- Moody's Analytics (2012), "DPLC: Methodology for Forecasting and Stress Testing US Vehicles ABS Deals" (white paper, 28 August 2012). Econometric model using loan characteristics, origination conditions, past pool performance and macro dynamics to produce scenario-based default, prepayment and severity vectors. [S] — [Moody's Analytics PDF](https://www.economy.com/home/products/samples/whitepapers/2012-08-28-DPLC-Methodology-for-Forecasting-and-Stress-Testing-US-Vehicles-ABS-Deals.pdf)
- Rating-agency auto ABS criteria size losses as stressed multiples of a base case, with recovery tied to stressed vehicle values. [S] — [S&P criteria archive](https://www.spglobal.com/ratings/en/regulatory/article/-/view/sourceId/12301313); [Scope Ratings methodology](https://scoperatings-web-backend.scoperatings.com/api/document/8da4a6ba-d291-441b-9f65-4c7a8833c02d)
- A Structured Finance Association note states auto recovery rates depend mostly on the state of the used car market at the time of sale (practitioner note, 2021). [S] — [SFA Research Corner](https://structuredfinance.org/wp-content/uploads/2021/04/SFA-Research-Corner-Trends-in-Auto-ABS.pdf)

**Nearest structural or dynamic neighbours**
- A Krahnen-coauthored paper at a BIS/BCBS event ("Risk Transfer with CDOs and Systemic Risk in Banking"; co-author not confirmed) simulates a bank that repeatedly securitises its loan book using Monte Carlo on a one-factor correlated default model. [S] — [BIS PDF](https://www.bis.org/bcbs/events/rtf06krahnen_etc.pdf)
- Bank of England Working Paper 372 (2009), "Funding liquidity risk in a quantitative model of systemic stability" (RAMSI; authors not confirmed). Feedback from bank failure to fire sales; household credit losses as PD × LGD × exposure. [S] — [Bank of England PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2009/funding-liquidity-risk-in-a-quantitative-model-of-systemic-stability.pdf)
- Capponi and co-author(s), "Pricing Residential Mortgage Credit Risk in the Post-GFC Era" (year and co-authors not confirmed). Foreclosure discount is a function of recent house price changes, so severity co-varies with market state. [S] — [Rutgers-hosted PDF](https://www.business.rutgers.edu/sites/default/files/documents/agostino-residential-mortage-credit-risk.pdf)
- Spiliopoulos (2015), "Systemic Risk and Default Clustering for Large Financial Systems", arXiv:1402.5352 (v3, 18 Feb 2015). Review of mean-field interacting-intensity models in which each name's default intensity depends on an idiosyncratic mean-reverting term, the portfolio loss rate (contagion) and an exogenous systematic factor; covers law-of-large-numbers, central-limit and large-deviations results for the pool loss distribution. [F] — [arXiv PDF](https://arxiv.org/pdf/1402.5352)
- Rutkowski and Tarca (2016), "Regulatory Capital Modelling for Credit Risk", arXiv:1412.1183. Derives the Basel asymptotic single risk factor model from first principles and generalises Vasicek's loss distribution beyond the Gaussian case. Used here as the full-text source for the Vasicek equations. [F] — [arXiv PDF](https://arxiv.org/pdf/1412.1183)
- Kanyambu, "A System Dynamics Model for Credit Risk Modelling and Simulation: The Case of Licensed Credit Reference Bureaus in Kenya" (KCA University thesis; year not confirmed). SD applied to borrower default risk; not securitisation, not journal-reviewed. [S] — [KCA repository](https://repository.kcau.ac.ke/bitstream/handle/123456789/826/Kanyambu-A%20System%20Dynamics%20Model%20For%20Credit%20Risk%20Modelling%20and%20Simulation%20The%20Case%20of%20Licensed%20Credit%20Reference%20Bureaus%20in%20Kenya.pdf?sequence=1&isAllowed=y)
- Medina-Olivares, Xia, Lessmann and Klein (2026), "Semi-structured multi-state delinquency model for mortgage default", arXiv:2603.26309. A discrete-time multi-state model of delinquency transitions combining a structured additive predictor (linear and smooth effects) with a neural network component, orthogonalised against the structured part for identifiability. This is "structure plus learned residual" at loan level, but the structure is statistical (an interpretable regression), and there is no market feedback. Title page and abstract read; the Freddie Mac validation detail is from the search snippet. [F for bibliographic details and method, S for the dataset] — [arXiv PDF](https://arxiv.org/pdf/2603.26309)
- The housing ABMs (Geanakoplos et al. 2012; Baptista et al. 2016) simulate mortgage default with house-price feedback but report market-level outcomes, not pool or tranche loss distributions. [S] — [Cowles DP 1852](https://cowles.yale.edu/sites/default/files/2022-08/d1852.pdf); [BoE SWP 619](https://www.bankofengland.co.uk/working-paper/2016/macroprudential-policy-in-an-agent-based-model-of-the-uk-housing-market)

### Core formulations

**Vasicek single-factor model** [EQ-as-published in a secondary source: Rutkowski and Tarca (2016), "Regulatory Capital Modelling for Credit Risk", arXiv:1412.1183, eqs. (2.4), (2.5), (2.21), (2.22), which that paper attributes to Vasicek (2002, "Loan portfolio value", Risk, 160-162). Vasicek's own article was not seen.] — [arXiv PDF](https://arxiv.org/pdf/1412.1183)

```
Latent asset variable:      W_i = √ρ_i · Y + √(1 − ρ_i) · Z_i                                  (eq. 2.4)
                            Y, Z_1, ..., Z_n standard Gaussian, mutually independent

Conditional PD:             p_i(y) = P( √ρ_i y + √(1 − ρ_i) Z_i < Φ^{-1}(p_i) )
                                   = Φ( ( Φ^{-1}(p_i) − √ρ_i · y ) / √(1 − ρ_i) )               (eq. 2.5)

Asymptotic homogeneous portfolio:   lim_{n→∞} L_n = η · p(Y)   almost surely                    (eq. 2.21)

Loss distribution (general conditional-independence form):
                            lim_{n→∞} P( L_n ≤ l ) = 1 − H( ( F^{-1}(p) − √(1 − γ²) · G^{-1}(l/η) ) / γ )   (eq. 2.22)
```

p_i = unconditional PD; Y = "systematic risk factor ... with each realisation describing a scenario of the economy"; η = loss given default; in (2.22) F, G, H are the distribution functions of the latent variable, the idiosyncratic factor and the systematic factor, and γ the factor loading. The paper states (2.22) "generalises the Vasicek (2002) formulation". Setting F = G = H = Φ and γ = √ρ gives the familiar Gaussian case [this substitution is mine, EQ-recalled]:

```
P( L ≤ l ) = Φ( ( √(1 − ρ) · Φ^{-1}(l/η) − Φ^{-1}(p) ) / √ρ )
q-quantile of the default fraction (Basel IRB kernel):   x_q = Φ( ( Φ^{-1}(p) + √ρ · Φ^{-1}(q) ) / √(1 − ρ) )
```

Two parameters (p, ρ). The correlation ρ is an input; Y is an unexplained i.i.d. shock with no dynamics.

**Default contagion as an interacting system (Spiliopoulos 2015 review)** [EQ-as-published, arXiv:1402.5352 eqs. (2), (3)] — [arXiv PDF](https://arxiv.org/pdf/1402.5352)

```
dλ^n_t = −α_n ( λ^n_t − λ̄_n ) dt + σ_n √(λ^n_t) dW^n_t + β^C_n dL^N_t + ε β^S_n λ^n_t dX_t,     λ^n_0 = λ^n_∘     (eq. 2)
L^N_t = (1/N) Σ_{n=1..N} 1{ τ_n ≤ t }                                                                              (eq. 3)
```

λ^n = default intensity of name n; the first two terms are a mean-reverting (CIR-type) idiosyncratic part; β^C_n dL^N_t is the contagion term (each default in the pool raises survivors' intensities); X is an exogenous systematic risk factor. This is the closest thing found in the credit literature to an endogenous feedback loop in default dynamics, but the feedback is a reduced-form coefficient β^C on the pool loss rate, not a modelled economic channel such as collateral prices or credit supply.

**Gaussian copula for default times (Li 2000)** [EQ-recalled] — [SSRN](https://papers.ssrn.com/abstract=189908)

```
C(u_1, ..., u_n) = Φ_n( Φ^{-1}(u_1), ..., Φ^{-1}(u_n) ; Σ ),        u_i = F_i(τ_i)
Simulation:  draw (X_1..X_n) ~ N(0, Σ);   τ_i = F_i^{-1}( Φ(X_i) )
```

F_i = marginal distribution of obligor i's default time τ_i; Σ = correlation matrix. With a one-factor Σ this reduces to the Vasicek structure.

**CreditMetrics (Gupton, Finger, Bhatia 1997)** [EQ-paraphrased; the mechanism, not the document's notation] — [MSCI-hosted PDF](https://www.msci.com/resources/technical_documentation/CMTD1.pdf)

```
Latent return:   r_i = Σ_k w_{ik} F_k + √(1 − R_i²) ε_i          (F_k = index/sector factors)
Rating at horizon = the bucket of r_i between thresholds  z_{g→g'} = Φ^{-1}( cumulative migration probability )
Portfolio value distribution = Monte Carlo over (F, ε), revaluing each exposure at its simulated rating.
```

**CreditPortfolioView (Wilson 1997)** [EQ-recalled in structure; sign convention of the logit differs across presentations and I did not see the original]

```
Default rate of segment j:    p_{j,t} = 1 / ( 1 + exp( y_{j,t} ) )         (some presentations use exp(−y))
Macro index:                  y_{j,t} = β_{j,0} + Σ_k β_{j,k} X_{k,t} + υ_{j,t}
Macro variables:              X_{k,t} = γ_{k,0} + γ_{k,1} X_{k,t−1} + γ_{k,2} X_{k,t−2} + e_{k,t}
```

Macro drives defaults; defaults do not feed back into macro. This is the template for regulatory "satellite" models.

**Generic macro-satellite stress model** [EQ-paraphrased; the common design, not any one institution's specification]

```
logit( PD_{s,t} ) = a_s + Σ_l b_{s,l}' · m_{t−l} + c_s' · pool characteristics + e_{s,t}
LGD_{s,t}         = d_s + g_s' · m_t  (e.g. collateral price index)
Loss_{s,t}        = PD_{s,t} · LGD_{s,t} · EAD_{s,t}
```

m_t is an exogenously supplied macro scenario path (regulatory or vendor). The Moody's Analytics vehicle ABS model is described in search as being of this type.

**Frailty model (Duffie, Eckner, Horel, Saita 2009)** [EQ-recalled; coefficient naming approximate] — [RePEc record](https://econpapers.repec.org/RePEc:bla:jfinan:v:64:y:2009:i:5:p:2089-2123)

```
Default intensity of firm i:   λ_{i,t} = exp( α + β' V_t + γ' U_{i,t} + η Y_t )
Frailty:                       dY_t = −κ Y_t dt + dB_t          (unobserved Ornstein-Uhlenbeck factor)
```

V_t = observed macro covariates, U_{i,t} = observed firm covariates, Y_t = latent common factor estimated by filtering. Y_t has dynamics but no economic content.

**What a structural-feedback pool model would add** [EQ-paraphrased; my illustration of the gap, not from any source]

```
Default_t   = h( borrower equity_t, payment burden_t, unemployment_t ; θ )
Repo_t      = Default_{t−lag}
UsedSupply_t= UsedSupply_{t−1} + Repo_t + other inflows_t − sales_t
UsedPrice_t = P( UsedSupply_t, demand_t ; θ )
Severity_t  = 1 − UsedPrice_t · recovery factor / balance_t
borrower equity_t = UsedPrice_t − balance_t          ← closes the loop
```

Here cross-pool correlation is an output of the shared UsedPrice and credit-supply states. No source found writes this down.

### Inferences
- In every standard approach, default correlation is an *input* (ρ, Σ, the frailty variance, or the covariance of macro factors). In a feedback simulator it would be an *output*. That is a substantive point of differentiation.
- The severity-collateral link practitioners describe for autos is a feedback loop the satellite design cannot represent because m_t is exogenous to the pool. Capponi's mortgage paper shows the one-directional version (market state to severity) is publishable; the closed loop for auto does not appear in what I found.
- The Vasicek conditional PD p(Z) is a useful bridge for exposition: a structural model can be described as replacing the i.i.d. Z with the state of a calibrated dynamic system.

### Gaps
- Searched and found nothing (four differently worded searches: system dynamics plus credit/securitisation; auto ABS structural model with used-car feedback; neural ODE/UDE/physics-informed plus credit portfolio; stock-flow or structural simulation with endogenous collateral feedback): any published structural-feedback, system dynamics, hybrid or neurosymbolic simulator producing correlated loss scenarios for loan pools or ABS tranches. This is a web-search-level negative. It does not cover SSRN full-text, tables of contents of the Journal of Structured Finance, Journal of Credit Risk or Journal of Fixed Income (not browsed), nor proprietary vendor models.
- Recalled, not verified and no link found: Vasicek (2002), "The Distribution of Loan Portfolio Value", Risk 15(12), 160-162 (one search for it returned nothing); Breeden, Thomas and McDonald (2008), "Stress-testing retail loan portfolios with dual-time dynamics", Journal of Risk Model Validation (age-period-cohort decomposition used for auto and card pools; a reduced-form alternative worth citing); ECB STAMP€ satellite-model documentation (Dees, Henry and Martin, eds., 2017); Federal Reserve supervisory methodology for auto loans.
- Could not open the Moody's DPLC paper or agency criteria to confirm exact model form; no equations from them are given.

## 7. Thin-data problem: calibrating with few cycles, and validating scenario generators

### Takeaway
There is an established toolkit for exactly this situation, mostly developed outside economics: informative priors from theory, Bayesian calibration with an explicit model-discrepancy term, history matching, approximate Bayesian computation and neural simulation-based inference, and simulation-based calibration to check the inference machinery. Output validation uses PIT histograms and proper scoring rules, with the known limitation that a handful of cycles gives very low power.

### Cited Findings
- Kennedy and O'Hagan (2001), "Bayesian calibration of computer models", Journal of the Royal Statistical Society B 63(3), 425-464. Calibrates simulator parameters while modelling simulator-reality discrepancy as a separate term. [M] — [DOI](https://doi.org/10.1111/1467-9868.00294)
- Vernon, Goldstein and Bower (2010), "Galaxy formation: a Bayesian uncertainty analysis", Bayesian Analysis 5(4), 619-669. Reference application of history matching with emulators. [M] — [DOI](https://doi.org/10.1214/10-BA524)
- History matching rules out implausible regions in waves using a Gaussian process emulator and an implausibility metric that includes observation error and model discrepancy; it does not produce a full posterior. [S] — ["Uncertainty Quantification for Agent Based Models: A Tutorial", arXiv:2409.16776](https://arxiv.org/pdf/2409.16776)
- McCulloch and co-authors (2022), "Calibrating Agent-Based Models Using Uncertainty Quantification Methods", JASSS 25(2), 1 (full author list not confirmed). History matching before ABC roughly halved the model runs needed versus ABC alone. [S] — [JASSS](https://www.jasss.org/25/2/1.html)
- "Improving Policy-Oriented Agent-Based Modeling with History Matching: A Case Study" (arXiv:2501.00616). Applies history matching to the Covasim model. [S] — [arXiv PDF](https://arxiv.org/pdf/2501.00616)
- Beaumont, Zhang and Balding (2002), "Approximate Bayesian Computation in Population Genetics", Genetics 162(4), 2025-2035. [M] — [DOI](https://doi.org/10.1093/genetics/162.4.2025)
- Cranmer, Brehmer and Louppe (2020), "The frontier of simulation-based inference", PNAS 117(48), 30055-30062. [M] — [DOI](https://doi.org/10.1073/pnas.1912789117)
- Dyer, Cannon, Farmer and Schmon (2024) propose assessment criteria for benchmarking SBI on economic simulators. [S] — [arXiv:2202.00625](https://arxiv.org/pdf/2202.00625)
- Talts, Betancourt, Simpson, Vehtari and Gelman (2018), "Validating Bayesian Inference Algorithms with Simulation-Based Calibration", arXiv:1804.06788. [S] — [arXiv:1804.06788](https://arxiv.org/abs/1804.06788v2)
- Gelman et al. (2020), "Bayesian Workflow", arXiv:2011.01808. [S] — [arXiv PDF](https://arxiv.org/pdf/2011.01808)
- Baumeister and Hamilton (2015): in set-identified models the prior's influence does not vanish with more data. [M] — [DOI](https://doi.org/10.3982/ECTA12356)
- Diebold, Gunther and Tay (1998), "Evaluating Density Forecasts with Applications to Financial Risk Management", International Economic Review 39(4), 863-883. [S] — [NYU archive working-paper copy](https://archive.nyu.edu/jspui/bitstream/2451/14779/1/SOR-98-6.pdf)
- Gneiting and Raftery (2007), "Strictly Proper Scoring Rules, Prediction, and Estimation", Journal of the American Statistical Association 102(477), 359-378. [M] — [DOI](https://doi.org/10.1198/016214506000001437)
- Berkowitz (2001), "Testing Density Forecasts, with Applications to Risk Management", Journal of Business and Economic Statistics 19(4), 465-474. [M] — [DOI](https://doi.org/10.1198/07350010152596718)
- Knüppel, Krüger and Pohle (2023), "Score-based calibration testing for multivariate forecast distributions", arXiv:2211.16362 (version dated 13 December 2023). PIT-based calibration tests "face various challenges" for multivariate forecasts; proposes two new test types based on proper scoring rules, applied to macroeconomic and financial series. [F] — [arXiv PDF](https://arxiv.org/pdf/2211.16362)
- Kimpton, Challenor and Salter (University of Exeter), "Uncertainty Quantification for Agent Based Models: A Tutorial", arXiv:2409.16776. Tutorial on emulation, sequential design and history matching for stochastic simulators, on a predator-prey ABM. Source for the implausibility equations below. [F] — [arXiv PDF](https://arxiv.org/pdf/2409.16776)
- "What is the best risk measure in practice? A comparison of standard measures" (arXiv:1312.1645) notes scenario generators must be backtested on the distribution and cites Blum's thesis on ESG backtesting. [S] — [arXiv PDF](https://arxiv.org/pdf/1312.1645)
- Flaig and Junike (2022) propose nearest-neighbour-distance measures and a memorisation test for validating a learned ESG. [S] — [arXiv:2109.10072](https://arxiv.org/abs/2109.10072v5)
- Oliva (2003): calibrate partial models sector by sector. [M] — [DOI](https://doi.org/10.1016/S0377-2217(02)00622-7)

### Core formulations

**Bayesian calibration with model discrepancy (Kennedy and O'Hagan 2001)** [EQ-recalled] — [DOI](https://doi.org/10.1111/1467-9868.00294)

```
z_i = ρ · η(x_i, θ) + δ(x_i) + e_i,        e_i ~ N(0, λ)
```

z_i = field observation at inputs x_i; η = simulator output at calibration parameters θ; ρ = scale; δ(·) = discrepancy function with a Gaussian process prior; e_i = observation error. Without δ, structural error is pushed into θ.

**History matching implausibility** [EQ-as-published in a tutorial source: Kimpton, Challenor and Salter, "Uncertainty Quantification for Agent Based Models: A Tutorial", arXiv:2409.16776, eqs. (5), (6). The original Vernon-Goldstein-Bower paper was not seen.] — [arXiv PDF](https://arxiv.org/pdf/2409.16776)

```
z = f(x) + d + e                                                         (eq. 5)
I(x) = | z − E(f(x)) | / sqrt( Var(e) + Var(d) + Var(f(x)) )             (eq. 6 — see caution below)
```

z = observation, f = the model, "d represents the discrepancy between the model and the true physical system and e is the observation error"; E(f(x)) and Var(f(x)) are the Gaussian-process emulator's posterior mean and variance. Caution: in the extracted text eq. (6) prints as |z − E(f(x))| with a stray "p" and a denominator without a visible root; I have written the conventional form (absolute difference over the root of summed variances), which is what I recall from Vernon et al., but the tutorial's exact exponent should be checked in the PDF. Per the tutorial, inputs whose implausibility exceeds a chosen threshold are discarded, the remaining space is "Not Ruled Out Yet (NROY)", and the procedure is repeated in waves. The conventional threshold of 3 is from memory [EQ-recalled], not from this source.

**Approximate Bayesian computation, rejection form (Beaumont, Zhang, Balding 2002 builds on this)** [EQ-recalled as the basic algorithm; the 2002 paper's own contribution is a regression adjustment I do not write out] — [DOI](https://doi.org/10.1093/genetics/162.4.2025)

```
1. draw θ* ~ p(θ)
2. simulate y* ~ p(y | θ*)
3. accept θ* if  d( s(y*), s(y_obs) ) ≤ ε
Accepted draws ~ p( θ | d(s(y*), s(y_obs)) ≤ ε )  ≈  p( θ | y_obs )
```

s(·) = summary statistics (for a cycle model: period, amplitude, peak timing, lead-lag correlations).

**Neural posterior estimation (Dyer et al. 2024)** — see section 4, eq. (21) as published.

**Simulation-based calibration (Talts et al. 2018)** [EQ-as-published, arXiv:1804.06788 eqs. (1), (2) and the rank statistic preceding Theorem 1] — [arXiv PDF](https://arxiv.org/pdf/1804.06788)

```
π(θ) = ∫ dỹ dθ̃  π(θ | ỹ) π(ỹ | θ̃) π(θ̃)                                  (eq. 1: data-averaged posterior equals the prior)

θ̃ ~ π(θ)
ỹ ~ π(y | θ̃)
{θ_1, ..., θ_L} ~ π(θ | ỹ)                                                (eq. 2)

r( {f(θ_1), ..., f(θ_L)}, f(θ̃) ) = Σ_{l=1..L} I[ f(θ_l) < f(θ̃) ]  ∈ [0, L]
```

Theorem 1 of the paper: for any joint distribution π(y, θ) and any one-dimensional function f of θ, this rank statistic is uniformly distributed over the integers [0, L]. Deviations from uniformity in the rank histogram diagnose a faulty inference algorithm or implementation.

**Probability integral transform** [EQ-as-published in Knüppel, Krüger and Pohle, "Score-based calibration testing for multivariate forecast distributions", arXiv:2211.16362, Definition 2.2, which credits Rosenblatt (1952); the Diebold-Gunther-Tay paper itself was not seen] — [arXiv PDF](https://arxiv.org/pdf/2211.16362)

```
Definition 2.2:   for a CDF H and univariate random variable W,   PIT_{H,W} = H(W)
If W ~ H:         PIT_{H,W} ~ U(0, 1)
Forecasting:      under auto-calibration,   PIT_{F,Y} | F ~ U(0, 1)
```

The paper notes that the PIT "readily generalizes to the multivariate case, but the uniformity result does not" — the reason PIT histograms alone are insufficient for a multi-variable scenario generator. The Diebold-Gunther-Tay time-series form [EQ-recalled] is z_t = ∫_{−∞}^{y_t} p_t(u) du, with z_t i.i.d. U(0,1) under correct density forecasts, checked by a histogram (uniformity) and correlograms of powers of (z_t − z̄) (independence).

**Berkowitz test (2001)** [EQ-recalled] — [DOI](https://doi.org/10.1198/07350010152596718)

```
z*_t = Φ^{-1}(z_t);    under a correct forecast  z*_t ~ iid N(0, 1)
Test via   z*_t − μ = ρ ( z*_{t−1} − μ ) + ε_t,   ε_t ~ N(0, σ²)
LR = −2 [ L(0, 1, 0) − L(μ̂, σ̂², ρ̂) ]  ~  χ²(3)
```

Designed to have more power than PIT-histogram tests in small samples.

**Proper scoring rules** [log score and energy score EQ-as-published in Knüppel, Krüger and Pohle, arXiv:2211.16362, section 3 and eq. (7), which cite Gneiting and Raftery (2007) and Székely and Rizzo (2005); CRPS, the β-generalisation and the sample forms are EQ-recalled from Gneiting-Raftery, which was not seen] — [arXiv PDF](https://arxiv.org/pdf/2211.16362); [Gneiting-Raftery DOI](https://doi.org/10.1198/016214506000001437)

```
As published (negative orientation, smaller is better):
   Log score:       LS(f, Y) = − log( f(Y) )
   Energy score:    ES(F, Y) = E_F‖X − Y‖ − 0.5 · E_F‖X − X*‖                 (eq. 7)
                    ‖·‖ Euclidean distance;  X, X* two independent draws from F

Recalled:
   CRPS (univariate):   CRPS(F, y) = ∫ ( F(x) − 1{x ≥ y} )² dx = E|X − y| − ½ E|X − X'|
   Generalised energy score, β ∈ (0, 2):   ES_β(F, y) = E‖X − y‖^β − ½ E‖X − X'‖^β     (β = 1 gives eq. 7; d = 1 gives CRPS)
   Sample versions for a scenario set {x_1, ..., x_m}:
        CRPS ≈ (1/m) Σ_i |x_i − y| − (1/(2m²)) Σ_i Σ_j |x_i − x_j|
        ES   ≈ (1/m) Σ_i ‖x_i − y‖ − (1/(2m²)) Σ_i Σ_j ‖x_i − x_j‖
```

Knüppel et al. state that the log score "requires the forecast density f in closed form", whereas the energy score "is widely applicable, in that its defining expectations in (7) can readily be estimated via empirical averages". That is the property that matters here: a feedback simulator produces scenario paths, not a closed-form density, so it can be scored with the energy score directly. A rule S is proper if the true distribution G minimises expected score, E_{y~G} S(G, y) ≤ E_{y~G} S(F, y) for all F [EQ-recalled].

### Inferences
- A defensible pipeline assembled from this literature: (1) priors on speeds and strengths from theory and micro or cross-sectional evidence; (2) prior predictive check that the model can produce cycles of plausible period and amplitude; (3) history matching to discard regions that cannot reproduce observed episodes; (4) full posterior by HMC if the model is differentiable, or neural SBI if not; (5) simulation-based calibration on synthetic data; (6) PIT and CRPS/energy-score backtests on rolling origins, with explicit low-power caveats.
- With three or four cycles, time-series backtests cannot discriminate between tail specifications. Cross-sectional replication (many pools, vintages, lenders or regions sharing structural parameters through a hierarchical prior) is the main way to gain effective sample size; I did not find a paper applying this to a structural credit feedback model.
- A Kennedy-O'Hagan discrepancy term δ (or an APHYNITY-style penalised learned residual) is the principled way to admit the theory equations are wrong somewhere without contaminating the estimated speeds.

### Gaps
- Searched and found nothing: Bayesian or SBI estimation of stock-flow-consistent macro models; any paper explicitly on eliciting priors from theory for dynamic models with few cycles (one search each).
- Not searched: partial identification proper (Manski; moment inequalities), prior elicitation methodology, multivariate scoring beyond the energy score (variogram score). Recalled only, unverified: Manski (2003), "Partial Identification of Probability Distributions", Springer; Blum (2005), ETH Zurich thesis on dynamic financial analysis and ESG backtesting.
- Could not confirm any published numerical evidence on the power of PIT or Berkowitz tests at sample sizes typical of credit cycles.

## 8. Conclusion: where the open ground appears to be

### Takeaway
Each ingredient of the proposed approach has solid prior art; the combination, applied to consumer or asset-backed credit, is what I did not find. The defensible positioning is "a new application and integration of established methods" (grey-box mechanistic modelling, Bayesian calibration of system dynamics models, real-estate-style stock-flow theory), not "a new method".

### Cited Findings
- Hybrid equation-plus-learning methods are established and already carry the "neurosymbolic" label in 2026, including in finance. — [Rackauckas et al.](https://arxiv.org/pdf/2001.04385); [Samadi and Schuppert, arXiv:2607.22811](https://arxiv.org/pdf/2607.22811); [ARTEMIS, arXiv:2603.18107](https://arxiv.org/pdf/2603.18107)
- A system-dynamics loop kept intact with a small learned residual has been published, in inventory control and in freight electrification, on simulated data. — [BULL-ODE, arXiv:2509.18105](https://arxiv.org/pdf/2509.18105); [Carli et al., arXiv:2605.30990](https://arxiv.org/pdf/2605.30990)
- The credit literature's nearest thing to endogenous default feedback is a reduced-form contagion coefficient on the pool loss rate. — [Spiliopoulos, arXiv:1402.5352](https://arxiv.org/pdf/1402.5352)
- Bayesian calibration of system dynamics models is published, with its authors noting limited uptake. — [Andrade and Duggan 2021](https://econpapers.repec.org/RePEc:bla:sysdyn:v:37:y:2021:i:4:p:283-309)
- Theory-given stock-flow structure producing endogenous asset-market cycles is long established in real estate. — [Wheaton 1999](https://econpapers.repec.org/RePEc:bla:reesec:v:27:y:1999:i:2:p:209-230); [Kummerow 1999](https://econpapers.repec.org/RePEc:jre:issued:v:18:n:1:1999:p:233-255)
- Simulation-based Bayesian inference for economic simulators is published with open code. — [Dyer et al. 2024](https://arxiv.org/pdf/2202.00625)
- Published auto ABS loss modelling located in this search is econometric with exogenous macro scenarios. — [Moody's Analytics DPLC 2012](https://www.economy.com/home/products/samples/whitepapers/2012-08-28-DPLC-Methodology-for-Forecasting-and-Stress-Testing-US-Vehicles-ABS-Deals.pdf)
- ML scenario generators in insurance and banking located here are statistical. — [Flaig and Junike 2022](https://arxiv.org/abs/2109.10072v5); [ECB WP 3270](https://ideas.repec.org/p/ecb/ecbwps/20263270.html)

### Inferences
Apparent open ground, in descending order of my confidence that it is really open:

1. **A structural-feedback simulator generating correlated loss scenarios for securitised consumer loan pools, with correlation emerging from shared loops and not supplied as a parameter.** Four targeted searches found nothing. In Vasicek, copula, frailty and satellite models, correlation is an input.
2. **Closing the collateral loop for autos** (defaults → repossessions → used supply → used prices → severity and borrower equity) inside a pool loss model. Practitioner sources describe the one-way dependence; I found no published closed-loop model.
3. **Full-system Bayesian estimation of a real-estate-style stock-flow market model used as a scenario generator with density backtests.** The pieces exist separately in real estate economics and system dynamics.
4. **Reporting discipline for thin data in a structural credit model**: prior-versus-data attribution, discrepancy term, simulation-based calibration, proper-score backtests. Tools are standard; I found no credit application assembling them.

What is *not* open ground and should not be claimed: combining equations with learned components; the term "neurosymbolic world model"; Bayesian calibration of difference-equation systems; theory-constrained macro scenario generation (SVAR, DSGE, semi-structural, ABM); using LLMs to draft causal structure.

A competing reading to weigh: the absence of published structural credit simulators may reflect a practitioner judgement that feedback models are too weakly identified to beat reduced-form factor models at pool level, not an oversight. Kummerow's explosive-cycle result and the Baumeister-Hamilton prior-dominance result both point at that risk.

### Gaps
- **Searched and found nothing** (web search, snippet level, 1-4 queries each): structural/SD/hybrid simulators for loan-pool or ABS loss scenarios; closed-loop auto collateral-severity models; neural ODE/UDE/PINN applied to credit portfolio dynamics with macro feedback; diffusion or normalising-flow macro scenario generators in central bank papers; Bayesian or SBI estimation of stock-flow-consistent models; benchmarks of SINDy or PCMCI on real macro or credit series.
- **Could not open**: any non-arXiv full text. Journal publishers, RePEc, Zenodo, SSRN, MSCI, SOA and central bank sites other than the Fed were not reachable; the NBER working-paper PDF for Hendershott et al. (w7912) returned 403 and was not retried. So the real estate papers (DiPasquale-Wheaton, Wheaton, Hendershott, Kummerow), the system dynamics calibration papers (Andrade-Duggan, Oliva, the Rahmandad-Oliva-Osgood book), the econometrics papers (Uhlig, Baumeister-Hamilton, Antolin-Diaz et al., An-Schorfheide) and the original credit papers (Vasicek, Li, CreditMetrics, Wilson, Duffie et al.) were not read. Not browsed: journal tables of contents, SSRN full-text, citation trails. Proprietary vendor and bank models are not observable.
- **Opened in full text (arXiv, 25 papers)**: 1711.10561, 1711.10566, 1806.07366, 2001.04385, 2010.04456, 1509.03580, 1702.07007, 2003.03685 (downloaded, not used), 1804.06788, 2202.00625, 2109.10072 (downloaded, not re-read beyond the abstract), 1907.06673, 2211.16362, 2409.16776, 1412.1183, 1402.5352, 2305.09783, 2503.21798, 2509.18105, 2603.18107, 2603.26309, 2605.30990, 2606.29799, 2607.22811, 2610.19955. "Read" here means text-extracted and searched for the formulations and claims cited; only the passages quoted were read closely.
- **Not searched (scope or budget)**: conditional GAN and diffusion literature for financial series beyond two references; partial identification; prior elicitation; LLM-driven equation discovery; vehicle-market durable-goods models; Federal Reserve and ECB satellite-model documentation (the Fed site is now reachable but I did not use it; another researcher's files in the shared scratchpad suggest it is being covered).
- **Verification debt on citations**: every [M] citation and every entry still marked "not confirmed". arXiv:2605.14493 and 2607.15077 remain search hits only.
- **Equation status summary.**
  - *As published, seen in the primary source*: PINN loss (both preprints); neural ODE; universal differential equation and its Lotka-Volterra example; APHYNITY; BULL-ODE inventory loop and its UDE form; Carli et al. hybrid form; ARTEMIS losses; SINDy; PCMCI's MCI test; Quant GANs objective; neural posterior estimation loss (Dyer et al.); simulation-based calibration; Spiliopoulos default-intensity system.
  - *As published, seen in a secondary source that restates it*: Vasicek factor model and conditional PD (via Rutkowski-Tarca); history-matching observation equation and implausibility (via Kimpton et al., with one ambiguous exponent); PIT definition, log score and energy score (via Knüppel et al.).
  - *Recalled, not checked*: Granger definition; generic stock-flow and delay forms; state-space form; SVAR and sign restrictions; DSGE state space; Wilkie inflation equation; regime-switching lognormal; DiPasquale-Wheaton four quadrants; rental adjustment equations; Gaussian copula; CreditPortfolioView; frailty intensity; Kennedy-O'Hagan; ABC rejection; Berkowitz test; CRPS and sample-score forms.
  - *Paraphrased (my formalisation, must be replaced by the authors' equations)*: **Wheaton (1999) difference equations**, **Kummerow loop**, **Andrade-Duggan likelihood**, **Antolin-Diaz et al. scenario restrictions**, DSGE-VAR prior, CreditMetrics mechanism, generic satellite model, symbolic regression objective, and the illustrative closed-loop auto model.
