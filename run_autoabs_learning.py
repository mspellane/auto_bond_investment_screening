"""What can be known about a pool's losses, and when: tests on every deal history in the lenders' prospectuses.

    python3 run_autoabs_learning.py                # all steps, about ten minutes
    python3 run_autoabs_learning.py --quick        # skips the month-by-month refits (steps 4 and 6)

Steps
  1  simple projection, scored against what happened: at issue and as the deal ages
  2  three-part split of monthly net loss; is the environment shared between lenders?
  3  with the environment taken as known, how fast is a pool's own quality learned?
  4  the three-part projection made in real time, refitted each month on what had been reported
  5  is the environment explained by used-vehicle prices, and is a pool worse when its loans were made at high prices?
  6  does that link improve projections made in real time?
  7  how often did losses exceed the projection, by how much, and how much of the uncertainty is shared

Every projection uses only months reported by its date. Output: outputs/autoabs_learning/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from autoabs import learning as ln

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs" / "autoabs_learning"
FRED = ROOT / "data" / "autoloop_public" / "fred"
AGES = (0, 6, 9, 12, 18, 24)
pd.set_option("display.width", 220)


def rms(errors) -> float:
    errors = np.asarray(errors, float)
    errors = errors[~np.isnan(errors)]
    return float(np.sqrt(np.mean(errors ** 2))) if len(errors) else float("nan")


def label(age: int) -> str:
    return "at issue" if age == 0 else f"{age}m"


def used_price_ratio() -> pd.Series:
    """Log of used-vehicle prices relative to new-vehicle prices (consumer price indices), by month count."""
    def read(name):
        t = pd.read_csv(FRED / f"{name}.csv", parse_dates=[0])
        return pd.Series(t.iloc[:, 1].to_numpy(float), index=pd.PeriodIndex(t.iloc[:, 0], freq="M"))
    ratio = np.log(read("CUSR0000SETA02") / read("CUSR0000SETA01")).dropna()
    ratio = ratio[ratio.index >= pd.Period("1994-01", "M")]
    ratio.index = [p.ordinal for p in ratio.index]
    return ratio


def price_gap(ratio: pd.Series, fitted_to: int) -> pd.Series:
    """The ratio less a straight line fitted on months up to `fitted_to`; later months are measured against the same line."""
    past = ratio[ratio.index <= fitted_to]
    slope, level = np.polyfit(past.index.to_numpy(float), past.to_numpy(), 1)
    return ratio - (level + slope * ratio.index.to_numpy(float))


def regress(y, columns, lags=18):
    """Least squares with standard errors that allow for neighbouring months being alike (Newey-West)."""
    X = np.column_stack(columns)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    meat = (X * r[:, None]).T @ (X * r[:, None])
    for lag in range(1, lags + 1):
        g = (X[lag:] * r[lag:, None]).T @ (X[:-lag] * r[:-lag, None])
        meat += (1 - lag / (lags + 1)) * (g + g.T)
    bread = np.linalg.pinv(X.T @ X)
    return b, np.sqrt(np.diag(bread @ meat @ bread)), r


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--horizon", type=int, default=36)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    H = args.horizon
    OUT.mkdir(parents=True, exist_ok=True)
    panel = ln.load_panel()
    deals = ln.deal_table(panel)
    flows = {key: g.set_index("month")["flow"] for key, g in panel.groupby("key")}
    summary: dict = {"horizon_months": H, "deals": int(len(deals)), "deal_months": int(len(panel)), "lenders": int(deals["group"].nunique()),
                     "first_issue": str(ln.period(deals["start"].min())), "last_issue": str(ln.period(deals["start"].max()))}
    print(f"{len(deals)} deals of {deals['group'].nunique()} lending programmes, issued {summary['first_issue']} to {summary['last_issue']}; {len(panel)} deal-months")
    print(deals.groupby(["tier", "group"]).agg(deals=("start", "count"), first=("year", "min"), last=("year", "max"), reached=("months", lambda s: int((s >= H).sum()))).to_string())

    # ------------------------------------------------------------------ 1. simple projection
    simple = ln.Simple(panel, H)
    rows = []
    for key, d in deals.iterrows():
        if d["months"] < H or simple.value(key, H) != simple.value(key, H):
            continue
        row = {"key": key, "group": d["group"], "tier": d["tier"], "year": d["year"], "start": int(d["start"]), "actual": np.log(simple.value(key, H))}
        earlier = simple.earlier(key, int(d["start"]) - 1)          # priced in the start month: reports through two months before are out
        row["simple_0"] = earlier[0][1] if earlier else np.nan
        done = [p for _, p, age in earlier if age >= H]
        row["last_finished"] = done[0] if done else np.nan
        row["average_finished"] = float(np.mean(done)) if len(done) >= 3 else np.nan
        for age in AGES[1:]:
            now = int(d["start"]) + age
            grow, spread = simple.growth(key, age, now)
            own = simple.value(key, age)
            row[f"simple_{age}"] = np.log(own) + grow if own == own else np.nan
            row[f"spread_{age}"] = spread
        rows.append(row)
    T = pd.DataFrame(rows).set_index("key")
    scored = T.dropna(subset=[f"simple_{a}" for a in AGES])
    print(f"\n1. Simple projection of net loss at {H} months: typical error in log points ({len(scored)} deals issued {scored['year'].min()}-{scored['year'].max()})")
    one = pd.DataFrame({name: {label(a): rms(g[f"simple_{a}"] - g["actual"]) for a in AGES} | {"deals": len(g)} for name, g in list(scored.groupby("tier")) + [("all", scored)]}).T
    print(one.round(3).to_string())
    rivals = T.dropna(subset=["simple_0", "last_finished", "average_finished"])
    print(f"   at issue, against plainer rules ({len(rivals)} deals): latest earlier deal {rms(rivals['simple_0'] - rivals['actual']):.3f}, last finished deal {rms(rivals['last_finished'] - rivals['actual']):.3f}, "
          f"average of finished deals {rms(rivals['average_finished'] - rivals['actual']):.3f}")
    by_year = pd.DataFrame({int(y): {"error at issue": rms(g["simple_0"] - g["actual"]), "average miss (+ = projected too high)": float((g["simple_0"] - g["actual"]).mean()), "deals": len(g)} for y, g in scored.groupby("year")}).T
    print("   by year issued:"); print(by_year.round(2).to_string())
    honest = {}
    for age in AGES[1:]:
        g = T.dropna(subset=[f"simple_{age}", f"spread_{age}"])
        z = (g["actual"] - g[f"simple_{age}"]) / g[f"spread_{age}"].clip(lower=1e-6)
        honest[label(age)] = {"spread among the lender's finished deals": float(g[f"spread_{age}"].median()), "actual error": rms(g[f"simple_{age}"] - g["actual"]), "outcomes within one spread (68% if honest)": float((z.abs() < 1).mean())}
    print("   the spread among a lender's finished deals understates the error:"); print(pd.DataFrame(honest).T.round(2).to_string())
    summary["simple"] = {"error_by_age": one.round(3).to_dict("index"), "by_year": by_year.round(3).to_dict("index"), "honesty": {k: {a: round(b, 3) for a, b in v.items()} for k, v in honest.items()}}

    # ------------------------------------------------------------------ 2. three parts
    by_lender = ln.Fit(panel.assign(env=panel["group"]), H)
    smooth = pd.DataFrame({g: np.log(s.where(by_lender.count[g] >= 4)).rolling(12, min_periods=9).mean() for g, s in by_lender.environment.items()})
    wanted = [g for g in ("AMCAR", "BLAST", "DRIVE", "EART", "SDART", "CARMX", "GMCAR", "WOART") if g in smooth]
    corr = smooth[wanted].corr(min_periods=36)
    print("\n2. Environment fitted lender by lender: correlation of its twelve-month level between lenders")
    print(corr.round(2).to_string())
    sub = [g for g in ("AMCAR", "BLAST", "DRIVE", "EART", "SDART") if g in corr]
    pairs = [corr.loc[a, b] for i, a in enumerate(sub) for b in sub[i + 1:] if corr.loc[a, b] == corr.loc[a, b]]
    full = ln.Fit(panel, H)
    fitted = panel["key"].map(full.quality).to_numpy() * np.array([full.age_pattern[g][m - 1] for g, m in zip(panel["group"], panel["month"])]) \
        * np.nan_to_num(np.array([full.environment[e].get(t, np.nan) for e, t in zip(panel["env"], panel["t"])]), nan=1.0)
    explained = {}
    for tier, idx in panel.groupby("env").groups.items():
        f, y = fitted[idx], panel.loc[idx, "flow"].to_numpy()
        base = y - panel.loc[idx].groupby("group")["flow"].transform("mean").to_numpy()
        explained[tier] = float(1 - ((y - f) ** 2).sum() / (base ** 2).sum())
    print(f"   between subprime lenders: {min(pairs):.2f} to {max(pairs):.2f}. Share of month-to-month variation in net loss explained by the three parts: " + ", ".join(f"{k} {v:.2f}" for k, v in explained.items()))
    levels = {env: full.yearly_level(env) for env in full.envs}
    print("   shared environment, twelve-month level each December (1.00 = average; its drift over the whole period is zero by convention):")
    for env, s in levels.items():
        print(f"     {env}: " + ", ".join(f"{k.year} {v:.2f}" for k, v in s[s.index.month == 12].items()))
    moves = {env: {f"{h} months": {"sd": float(np.log(s).diff(h).std()), "p95": float(np.log(s).diff(h).quantile(0.95)), "largest": float(np.log(s).diff(h).max())} for h in (12, 24, 36)} for env, s in levels.items()}
    print("   change in its log level: " + "; ".join(f"{env} over 36 months sd {m['36 months']['sd']:.2f}, largest rise {m['36 months']['largest']:.2f}" for env, m in moves.items()))
    pd.DataFrame({env: s for env, s in full.environment.items()}).rename(index=lambda i: str(ln.period(i))).to_csv(OUT / "environment_by_month.csv")
    full.quality.rename("quality").to_frame().join(deals[["group", "tier", "start", "months"]]).assign(issued=lambda d: [str(ln.period(s)) for s in d["start"]]).to_csv(OUT / "pool_quality.csv")
    summary["three_parts"] = {"correlation_between_subprime_lenders": [round(min(pairs), 2), round(max(pairs), 2)], "explained": {k: round(v, 2) for k, v in explained.items()},
                              "environment_moves": {e: {h: {k: round(x, 2) for k, x in v.items()} for h, v in m.items()} for e, m in moves.items()}}

    # ------------------------------------------------------------------ 3. environment known
    def remaining(key, age, fit, env_path):
        d = deals.loc[key]
        return float((fit.age_pattern[d["group"]][age:H] * env_path).sum())

    def env_known(key, ages):
        d = deals.loc[key]
        return np.nan_to_num(np.array([full.environment[d["env"]].get(d["start"] + a - 1, np.nan) for a in ages]), nan=1.0)

    for key in T.index:
        d = deals.loc[key]
        path = env_known(key, np.arange(1, H + 1))
        older = sorted(((int(o["start"]), other) for other, o in deals[(deals["group"] == d["group"]) & (deals["start"] < d["start"])].iterrows()), reverse=True)
        prior = np.nan
        for other_start, other in older:
            n = int(min(deals.loc[other, "months"], d["start"] - 1 - other_start))
            if n >= 6:
                prior = ln.quality_from(flows[other], other_start, n, full.age_pattern[d["group"]], full.environment[d["env"]]); break
        T.loc[key, "pool_0"] = np.log(prior * remaining(key, 0, full, path)) if prior == prior and prior > 0 else np.nan
        for age in AGES[1:]:
            q = ln.quality_from(flows[key], int(d["start"]), age, full.age_pattern[d["group"]], full.environment[d["env"]])
            so_far = float(simple.loss[key].get(age, 0.0))
            T.loc[key, f"pool_{age}"] = np.log(max(so_far + q * remaining(key, age, full, path[age:]), 1e-3))
    known = T.dropna(subset=[f"pool_{a}" for a in AGES])
    three = pd.DataFrame({name: {label(a): rms(g[f"pool_{a}"] - g["actual"]) for a in AGES} | {"deals": len(g)} for name, g in list(known.groupby("tier")) + [("all", known)]}).T
    print(f"\n3. With the shared environment taken as known: typical error from the pool's own quality alone ({len(known)} deals issued {known['year'].min()}-{known['year'].max()})")
    print(three.round(3).to_string())
    summary["pool_only"] = three.round(3).to_dict("index")

    # ------------------------------------------------------------------ 5. used prices (before 4 and 6, which need the series)
    ratio = used_price_ratio()
    gap = price_gap(ratio, pd.Period("2019-12", "M").ordinal)
    print("\n5. Used-vehicle prices (relative to new, less the pre-2020 trend), December: " + ", ".join(f"{ln.period(i).year} {v:+.2f}" for i, v in gap.items() if ln.period(i).month == 12 and ln.period(i).year >= 2006))
    price = {}
    for env in full.envs:
        e = full.environment[env][full.count[env] >= 6].dropna()
        d = pd.DataFrame({"y": np.log(e), "p": gap.reindex(e.index)}).dropna()
        for name, part in (("all months", d), ("before March 2020", d[d.index < pd.Period("2020-03", "M").ordinal]), ("from March 2020", d[d.index >= pd.Period("2020-03", "M").ordinal])):
            if len(part) < 40:
                continue
            season = pd.get_dummies(np.array([ln.period(i).month for i in part.index]), drop_first=True).to_numpy(float)
            trend = (np.arange(len(part)) - len(part) / 2) / 12.0
            b, se, r = regress(part["y"].to_numpy(), [np.ones(len(part)), trend, part["p"].to_numpy(), season])
            _, _, r0 = regress(part["y"].to_numpy(), [np.ones(len(part)), trend, season])
            price[f"{env}, {name}"] = {"coefficient": float(b[2]), "t": float(b[2] / se[2]), "explained beyond trend and season": float(1 - (r ** 2).sum() / (r0 ** 2).sum()), "months": len(part),
                                       "price range": f"{part['p'].min():+.2f} to {part['p'].max():+.2f}"}
    print("   environment on used prices (log on log, with trend and season):"); print(pd.DataFrame(price).T.round(2).to_string())
    made = gap.rolling(6).mean()             # a pool's loans were made over about the six months before issue
    q = deals.join(full.quality.rename("quality"))
    q = q[(q["months"] >= 12)].assign(price_made=[made.get(int(s) - 1, np.nan) for s in q[q["months"] >= 12]["start"]]).dropna(subset=["quality", "price_made"])
    mirror = {}
    for name, part in (("subprime", q[q["tier"] == "subprime"]), ("prime", q[q["tier"] == "prime"]), ("subprime issued before 2020", q[(q["tier"] == "subprime") & (q["year"] < 2020)]),
                       ("subprime issued 2020 on", q[(q["tier"] == "subprime") & (q["year"] >= 2020)]), ("prime issued before 2020", q[(q["tier"] == "prime") & (q["year"] < 2020)])):
        if len(part) < 25:
            continue
        fe = pd.get_dummies(part["group"]).to_numpy(float)
        X = np.column_stack([part["price_made"].to_numpy(), (part["start"].to_numpy() - part["start"].mean()) / 12.0, fe])
        y = np.log(part["quality"].to_numpy())
        b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b
        cluster = (part["start"].to_numpy() // 6)             # deals issued in the same half-year share their conditions
        meat = np.zeros((X.shape[1], X.shape[1]))
        for c in np.unique(cluster):
            s = (X[cluster == c] * r[cluster == c, None]).sum(axis=0); meat += np.outer(s, s)
        bread = np.linalg.pinv(X.T @ X); se = np.sqrt(np.diag(bread @ meat @ bread))
        b0, *_ = np.linalg.lstsq(X[:, 1:], y, rcond=None); r0 = y - X[:, 1:] @ b0
        mirror[name] = {"coefficient": float(b[0]), "t": float(b[0] / se[0]), "explained beyond lender and trend": float(1 - (r ** 2).sum() / (r0 ** 2).sum()), "deals": len(part),
                        "price range": f"{part['price_made'].min():+.2f} to {part['price_made'].max():+.2f}"}
    print("   pool quality on used prices when its loans were made (lender effects and a trend taken out):"); print(pd.DataFrame(mirror).T.round(2).to_string())
    summary["used_prices"] = {"environment": {k: {a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()} for k, v in price.items()},
                              "pool_quality": {k: {a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()} for k, v in mirror.items()}}

    # ------------------------------------------------------------------ 4 and 6. real time
    if not args.quick:
        last = int(panel["t"].max())
        months = sorted({int(deals.loc[key, "start"]) + a for key in T.index for a in AGES})
        earliest = int(panel["t"].min()) + 30
        track = []
        for now in months:
            if now < earliest or now > last + 1:
                continue
            data = panel[panel["t"] <= now - 1]
            if data["key"].nunique() < 8:
                continue
            fit = ln.Fit(data, H)
            g_all = price_gap(ratio, now - 1)
            g_known = g_all[g_all.index <= now - 1]
            g = g_known.to_numpy()
            rho = float(np.clip((g[1:] * g[:-1]).sum() / (g[:-1] ** 2).sum(), 0.90, 0.999))
            made_then = g_known.rolling(6).mean()
            k_env, k_quality = {}, {}
            for env in fit.envs:
                e = fit.environment[env][fit.count[env] >= 6].dropna()
                d = pd.DataFrame({"y": np.log(e), "p": g_known.reindex(e.index)}).dropna()
                if len(d) >= 48 and d["p"].std() > 0.01:
                    season = pd.get_dummies(np.array([ln.period(i).month for i in d.index]), drop_first=True).to_numpy(float)
                    k_env[env] = float(np.linalg.lstsq(np.column_stack([np.ones(len(d)), np.arange(len(d)) / 12.0, d["p"].to_numpy(), season]), d["y"].to_numpy(), rcond=None)[0][2])
                else:
                    k_env[env] = 0.0
            aged = [k for k in fit.quality.index if min(int(deals.loc[k, "months"]), now - int(deals.loc[k, "start"])) >= 12]
            seen = deals.loc[aged].assign(q=np.log(fit.quality.reindex(aged)).to_numpy(), p=[made_then.get(int(s) - 1, np.nan) for s in deals.loc[aged, "start"]]).dropna(subset=["q", "p"])
            for env, part in seen.groupby("env"):
                if len(part) >= 25 and part["p"].std() > 0.01:
                    X = np.column_stack([part["p"].to_numpy(), (part["start"].to_numpy() - now) / 12.0, pd.get_dummies(part["group"]).to_numpy(float)])
                    k_quality[env] = float(np.linalg.lstsq(X, part["q"].to_numpy(), rcond=None)[0][0])
            track.append({"month": str(ln.period(now)), "price_gap": float(g[-1]), "persistence": rho} | {f"environment_{k}": v for k, v in k_env.items()} | {f"quality_{k}": v for k, v in k_quality.items()})
            for key in T.index:
                d = deals.loc[key]
                age = now - int(d["start"])
                if age not in AGES or d["group"] not in fit.age_pattern or d["env"] not in fit.environment:
                    continue
                level, season = fit.level(d["env"]), fit.season(d["env"])
                t = int(d["start"]) + np.arange(age + 1, H + 1) - 1
                base = fit.age_pattern[d["group"]][age:H] * level * np.array([np.exp(season[ln.period(x).month]) for x in t])
                so_far = float(simple.loss[key].get(age, 0.0)) if age else 0.0
                if age == 0:
                    older = sorted(((int(deals.loc[o, "start"]), o) for o in fit.quality.index if deals.loc[o, "group"] == d["group"] and deals.loc[o, "start"] < d["start"]
                                    and min(int(deals.loc[o, "months"]), now - 1 - int(deals.loc[o, "start"])) >= 6), reverse=True)
                    if not older:
                        continue
                    quality = float(fit.quality[older[0][1]])
                    shift = made_then.get(int(d["start"]) - 1, np.nan) - made_then.get(older[0][0] - 1, np.nan)
                    quality_priced = quality * np.exp(k_quality.get(d["env"], 0.0) * shift) if shift == shift else quality
                else:
                    quality = quality_priced = float(fit.quality.get(key, np.nan))
                k = k_env.get(d["env"], 0.0)
                recent = float(g_known.iloc[-12:].mean())
                T.loc[key, f"stay_{age}"] = np.log(max(so_far + quality * base.sum(), 1e-3))
                T.loc[key, f"drift_{age}"] = np.log(max(so_far + quality_priced * (base * np.exp(k * (g[-1] * rho ** (t - (now - 1)) - recent))).sum(), 1e-3))
                T.loc[key, f"foreseen_{age}"] = np.log(max(so_far + quality_priced * (base * np.exp(k * (g_all.reindex(t).ffill().to_numpy() - recent))).sum(), 1e-3))
        pd.DataFrame(track).to_csv(OUT / "sensitivities_as_estimated.csv", index=False)
        both = T.dropna(subset=[f"{m}_{a}" for m in ("simple", "stay", "drift", "foreseen") for a in AGES])
        names = {"simple": "simple", "stay": "three parts, environment stays where it is", "drift": "three parts, used prices drift back to trend", "foreseen": "three parts, used prices known in advance"}

        def compare(g):
            return pd.DataFrame({title: {label(a): rms(g[f"{m}_{a}"] - g["actual"]) for a in AGES} for m, title in names.items()}).T.round(3)

        print(f"\n4 and 6. Projections made in real time, typical error ({len(both)} deals issued {both['year'].min()}-{both['year'].max()})")
        print(compare(both).to_string())
        summary["real_time"] = {"all": compare(both).to_dict("index")}
        for name, g in list(both.groupby("tier")) + [("issued 2012-2019", both[(both["year"] >= 2012) & (both["year"] <= 2019)]), ("issued 2020 on", both[both["year"] >= 2020])]:
            if len(g) > 10:
                print(f"   {name} ({len(g)} deals)"); print(compare(g).to_string())
                summary["real_time"][name] = compare(g).to_dict("index")
        tr = pd.DataFrame(track)
        print("   sensitivity of the environment to used prices as it could be estimated at the time (December): " + ", ".join(
            f"{r.month[:4]} {getattr(r, 'environment_subprime', float('nan')):+.1f}" for r in tr[tr["month"].str[5:] == "12"].iloc[::2].itertuples()))

    # ------------------------------------------------------------------ 7. how often, and how much is shared
    print("\n7. Share of deals whose net loss exceeded the simple projection by more than:")
    frequency = {}
    for tier, g in T.dropna(subset=[f"simple_{a}" for a in AGES]).groupby("tier"):
        if len(g) < 20:
            continue
        table = pd.DataFrame({label(a): ln.exceedance(g["actual"] - g[f"simple_{a}"]) | {"came in lower": float((g["actual"] < g[f"simple_{a}"]).mean())} for a in AGES}).T
        print(f"   {tier}, {len(g)} deals issued {g['year'].min()}-{g['year'].max()}"); print((table * 100).round(1).to_string())
        late = {int(y): f"{100 * (h['actual'] - h['simple_0'] > np.log(1.4)).mean():.0f}% of {len(h)}" for y, h in g.groupby("year")}
        print("   by year issued, share above the at-issue projection by more than 40%: " + ", ".join(f"{y} {v}" for y, v in late.items()))
        frequency[tier] = (table * 100).round(1).to_dict("index")
    shared = {}
    both = T.dropna(subset=[f"{m}_{a}" for m in ("simple", "pool") for a in AGES])
    for tier, g in both.groupby("tier"):
        if len(g) >= 20:
            shared[tier] = {label(a): round(1 - min(rms(g[f"pool_{a}"] - g["actual"]) ** 2 / rms(g[f"simple_{a}"] - g["actual"]) ** 2, 1.0), 2) for a in AGES}
    print("   share of the uncertainty that is common to all deals, not the pool's own: " + "; ".join(f"{k}: " + ", ".join(f"{a} {v:.0%}" for a, v in s.items()) for k, s in shared.items()))
    summary["frequency_above_projection"] = frequency
    summary["share_common"] = shared
    T.round(4).to_csv(OUT / "projections_by_deal.csv")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(f"\nwritten to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
