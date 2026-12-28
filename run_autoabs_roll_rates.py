"""Measure how late loans move month to month, by how late they are, from loan-level filings.

    python run_autoabs_roll_rates.py <monthly panel folder> [--out outputs/autoabs_roll_rates]

A loan 30 to 89 days late can catch up, stay, or slip to 90 or more days late; from there it can catch
up, stay, or be charged off. Charge-offs come almost only from the second stage, so a new pool, which
starts with nobody late, has no losses for its first few months. Also saved: the monthly rates of
falling late and of prepaying by loan age, the share of the balance lost by loan age at charge-off, and
when recoveries arrive.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from autoloop import loan_transitions as lt
from autoloop.loan_level import DEALS

CURRENT, EARLY, SERIOUS, CHARGED_OFF, PAID = "current", "late_30_89", "late_90_plus", "charged_off", "paid"
AGE_BANDS = [0, 9, 15, 21, 27, 36, 48, 120]   # loan age at charge-off, months
LAG_MONTHS = 36


def stage(panel: pd.DataFrame) -> pd.Series:
    days = panel["currentDelinquencyStatus"].fillna(0)
    out = pd.Series(np.where(days >= 90, SERIOUS, np.where(days >= 30, EARLY, CURRENT)), index=panel.index, dtype=object)
    out[panel["condition"] == lt.PAID] = PAID
    out[panel["condition"] == lt.CHARGED_OFF] = CHARGED_OFF
    out[panel["condition"] == lt.OTHER] = "other"
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("panel", type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs/autoabs_roll_rates"))
    parser.add_argument("--deal", action="append", metavar="LABEL=TIER",
                        help="measure these deals instead of the standard four, e.g. --deal 'Exeter 2021-1=exeter'; "
                             "the tiers named are added to the saved rates and the others are kept")
    args = parser.parse_args()
    deals = dict(DEALS) if not args.deal else {spec.rsplit("=", 1)[0]: (None, spec.rsplit("=", 1)[1]) for spec in args.deal}
    tiers = list(dict.fromkeys(tier for _, tier in deals.values()))
    args.out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)

    counts, by_age, severity, timing = {}, [], [], {}
    for label, (_, tier) in deals.items():
        panel = lt.load_deal(args.panel / label.replace(" ", "_"))
        panel["stage"] = stage(panel)
        nxt = panel.groupby("assetNumber")[["stage", "month"]].shift(-1)
        moves = panel.assign(next_stage=nxt["stage"], next_month=nxt["month"])
        consecutive = (moves["next_month"] - moves["month"]).apply(lambda d: getattr(d, "n", np.nan)) == 1
        moves = moves[consecutive & moves["stage"].isin([CURRENT, EARLY, SERIOUS])]
        table = pd.crosstab(moves["stage"], moves["next_stage"])
        counts[label] = table
        ages = moves[(moves["stage"] == CURRENT) & (moves["age"] <= 84)].groupby("age")
        late = moves[(moves["stage"] == EARLY) & (moves["age"] <= 84)].groupby("age")
        by_age.append(pd.DataFrame({"deal": label, "tier": tier, "loans": ages.size(),
                                    "entry": ages["next_stage"].apply(lambda s: s.isin([EARLY, SERIOUS]).mean()),
                                    "prepay": ages["next_stage"].apply(lambda s: (s == PAID).mean()),
                                    "late_loans": late.size(),
                                    "early_cure": late["next_stage"].apply(lambda s: s.isin([CURRENT, PAID]).mean()),
                                    "early_to_serious": late["next_stage"].apply(lambda s: (s == SERIOUS).mean())}).reset_index())
        # charge-offs with at least a year of recoveries observed: loss share by loan age at charge-off
        off = lt.charge_offs(panel)
        origin = pd.to_datetime(panel.groupby("assetNumber")["originationDate"].first(), format="%m/%Y", errors="coerce").dt.to_period("M")
        off["age"] = [(a.year - b.year) * 12 + a.month - b.month if pd.notna(b) else np.nan for a, b in zip(off["charge_off_month"], origin.reindex(off.index))]
        seasoned = off[(off["months_of_recovery_observed"] >= 12) & off["age"].notna()]
        band = pd.cut(seasoned["age"], AGE_BANDS)
        severity.append(pd.DataFrame({"deal": label, "tier": tier, "charge_offs": seasoned.groupby(band, observed=False).size(),
                                      "balance": seasoned.groupby(band, observed=False)["balance_before"].sum(),
                                      "net_loss": seasoned.groupby(band, observed=False)["net_loss"].sum()}).reset_index(names="age_band"))
        # when recoveries arrive, in months after charge-off, for charge-offs followed for two years or more
        ids = off.index[off["months_of_recovery_observed"] >= 24]
        sub = panel[panel["assetNumber"].isin(ids)][["assetNumber", "month", "recoveredAmount"]]
        first_off = sub["assetNumber"].map(off["charge_off_month"])
        lag = np.array([(a.year - b.year) * 12 + a.month - b.month for a, b in zip(sub["month"], first_off)])
        received = sub["recoveredAmount"].fillna(0).groupby(np.clip(lag, 0, LAG_MONTHS - 1)).sum().reindex(range(LAG_MONTHS), fill_value=0.0)
        timing[label] = (received / received.sum()).to_numpy()
        print(f"{label}: {len(moves):,} loan-months, {len(seasoned):,} seasoned charge-offs", flush=True)

    result = {}
    for tier in tiers:
        total = sum(counts[label] for label, (_, t) in deals.items() if t == tier)
        total = total.reindex(index=[CURRENT, EARLY, SERIOUS], columns=[CURRENT, EARLY, SERIOUS, CHARGED_OFF, PAID], fill_value=0)
        share = total.div(total.sum(axis=1), axis=0)
        late = total.loc[[EARLY, SERIOUS]].sum()
        result[tier] = {
            "early_cure": float(share.loc[EARLY, CURRENT] + share.loc[EARLY, PAID]), "early_to_serious": float(share.loc[EARLY, SERIOUS]),
            "early_charge_off": float(share.loc[EARLY, CHARGED_OFF]),
            "serious_cure": float(share.loc[SERIOUS, CURRENT] + share.loc[SERIOUS, PAID]), "serious_to_early": float(share.loc[SERIOUS, EARLY]),
            "serious_charge_off": float(share.loc[SERIOUS, CHARGED_OFF]),
            "share_of_late_that_is_serious": float(total.loc[SERIOUS].sum() / total.loc[[EARLY, SERIOUS]].sum().sum()),
            "all_late_cure": float((late[CURRENT] + late[PAID]) / late.sum()), "all_late_charge_off": float(late[CHARGED_OFF] / late.sum()),
        }
        print(f"\n{tier}: where a loan is a month later, by where it is now (share of row)")
        print(share.round(4).to_string())
    curves = pd.concat(by_age)
    smooth = {}
    for tier, g in curves.groupby("tier"):
        frame = {}
        for column, weight, enough in (("entry", "loans", 2000), ("prepay", "loans", 2000), ("early_cure", "late_loans", 300), ("early_to_serious", "late_loans", 300)):
            w = g.pivot(index="age", columns="deal", values=weight).fillna(0)
            v = g.pivot(index="age", columns="deal", values=column)
            mean = (v.fillna(0) * w).sum(axis=1) / w.sum(axis=1)
            mean = mean.where(w.sum(axis=1) >= enough)   # thin ages are unreliable
            frame[column] = mean.rolling(5, center=True, min_periods=1).mean().reindex(range(0, 85)).interpolate().ffill().bfill()
        smooth[tier] = pd.DataFrame(frame)
        for column in frame:
            result[tier][column + "_by_age"] = [round(float(x), 6) for x in smooth[tier][column]]
    print("\nMonthly rates by loan age (smoothed):")
    print(pd.concat({t: s.loc[[1, 3, 6, 9, 12, 18, 24, 36, 48, 60, 72]] for t, s in smooth.items()}, axis=1).round(4).to_string())
    losses = pd.concat(severity)
    print("\nShare of the balance lost on charge-off, by loan age at charge-off:")
    for tier, g in losses.groupby("tier"):
        total = g.groupby("age_band", observed=False)[["balance", "net_loss", "charge_offs"]].sum()
        share = total["net_loss"] / total["balance"]
        print(f"  {tier}: " + ", ".join(f"{band}: {value:.3f}" for band, value in share.items()) + f"; overall {total['net_loss'].sum() / total['balance'].sum():.3f}")
        middles = [(band.left + min(band.right, 60)) / 2 for band in share.index]
        result[tier]["severity_by_age"] = [round(float(x), 5) for x in np.interp(np.arange(85), middles, share.to_numpy())]
        result[tier]["severity_overall"] = float(total["net_loss"].sum() / total["balance"].sum())
        # recoveries have slowed, so the timing is taken from the tier's most recent deal
        latest = [label for label, (_, t) in deals.items() if t == tier][-1]
        result[tier]["recovery_lags"] = [round(float(x), 5) for x in timing[latest]]
        result[tier]["recovery_lags_from"] = latest
        print(f"  {tier} recoveries received within 0, 1, 2, 3, 6, 12 and 24 months of charge-off: "
              + "; ".join(f"{label} " + ", ".join(f"{timing[label][: m + 1].sum():.2f}" for m in (0, 1, 2, 3, 6, 12, 24))
                          for label, (_, t) in deals.items() if t == tier))
    tag = "" if not args.deal else "_" + "_".join(tiers)
    losses.assign(age_band=losses["age_band"].astype(str)).to_csv(args.out / f"severity_by_age{tag}.csv", index=False)
    print("\nStage rates:")
    print(pd.DataFrame({t: {k: v for k, v in r.items() if not isinstance(v, list)} for t, r in result.items()}).round(4).to_string())
    saved = args.out / "roll_rates.json"
    if args.deal and saved.exists():
        result = {**json.loads(saved.read_text()), **result}
    saved.write_text(json.dumps(result, indent=1))
    curves.to_csv(args.out / f"rates_by_age{tag}.csv", index=False)
    print(f"\nWrote results to {args.out}")


if __name__ == "__main__":
    main()
