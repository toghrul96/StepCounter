# evaluate.py: runs every recording in the manifest and compares it with the real count (CENG-3)
# Usage: python evaluate.py              (all recordings in data/manifest.csv)
#        python evaluate.py --worst 3    (failure figures for the 3 worst recordings)
#        python evaluate.py --sweep      (parameter sweep + filter response, Experiment 3)
# Output (all in results/):
#   per_recording.csv  one row per recording
#   summary.csv        position x activity table (report, Experiment 4)
#   error_plot.png     signed step error of every recording
#   worst/<name>.png   filtered signal + peaks + spectrum for the worst recordings
#   parameter_sweep.csv  mean absolute step error (%), cut-off x prominence (only with --sweep)
#   filter_response.png  filter frequency response (only with --sweep)
import argparse, os
import numpy as np
import pandas as pd
import config as C
from stepcounter import analyze

COLORS = {"hand": "#257de0", "pocket": "#f47230", "bag": "#00b894"}   # one fixed color per position


def load_table(path=C.MANIFEST):
    """Read the manifest. Unlike recordings.load_manifest() we also need position and activity."""
    df = pd.read_csv(path, encoding="utf-8-sig")
    df = df.dropna(subset=[C.MANIFEST_STEPS_COL])          # skip rows without a real count yet
    df[C.MANIFEST_STEPS_COL] = df[C.MANIFEST_STEPS_COL].astype(int)
    return df


def evaluate_one(row):
    """Run the program on one recording and compare it with the real count.
    Returns (result row, analyze() output). A broken file does not stop the others."""
    name = row[C.MANIFEST_FILE_COL]
    n_true = row[C.MANIFEST_STEPS_COL]
    out = {"file": name, "member": row[C.MANIFEST_MEMBER_COL], "phone": row[C.MANIFEST_PHONE_COL],
           "position": row[C.MANIFEST_POSITION_COL], "activity": row[C.MANIFEST_ACTIVITY_COL],
           "true_steps": n_true, "error": ""}
    try:
        r = analyze(os.path.join(C.RAW_DIR, name))
    except (FileNotFoundError, ValueError) as e:
        out["error"] = str(e)
        return out, None

    n = r["steps"]
    out["est_steps"] = n
    if n_true == 0:
        # Still recording: a percentage is not defined (division by 0), count false steps instead
        out["false_steps"] = n
        return out, r

    out["err_pct"] = 100.0 * (n - n_true) / n_true          # sign: + counted too many, - too few
    out["abs_err_pct"] = abs(out["err_pct"])

    # Both cadences come from analyze() (stepcounter.py), so the two programs always agree.
    out["cad_spectrum"] = r["cadence_spectrum"]
    out["cad_peaks"] = r["cadence_peaks"]          # first peak -> last peak, see analyze()
    # Reference cadence from the REAL count: 60 * N_true / T_walk (report, Section 6.5).
    # We did not time the walk by hand, so T_walk comes from the peaks:
    # the n detected steps took 60 * n / cad_peaks seconds, so
    # 60 * N_true / T_walk = cad_peaks * N_true / n.
    out["cad_true"] = out["cad_peaks"] * n_true / n if n > 0 else np.nan
    out["cad_err"] = out["cad_spectrum"] - out["cad_true"]
    # Two independent cadence estimates that disagree = a recording worth looking at
    out["mismatch"] = abs(out["cad_spectrum"] - out["cad_peaks"]) > C.CADENCE_MISMATCH
    return out, r


def evaluate_all():
    """Every manifest row -> one table. Also keeps analyze() outputs for the failure figures."""
    rows, details = [], {}
    for _, row in load_table().iterrows():
        out, r = evaluate_one(row)
        rows.append(out)
        if r is not None:
            details[out["file"]] = r
    cols = ["file", "member", "phone", "position", "activity", "true_steps", "est_steps",
            "err_pct", "abs_err_pct", "false_steps", "cad_spectrum", "cad_peaks", "cad_true",
            "cad_err", "mismatch", "error"]
    return pd.DataFrame(rows).reindex(columns=cols), details


def summary_table(df):
    """Position x activity table.
    Moving activities: mean ABSOLUTE step error (%). Absolute, because +5 and -5 would average to 0.
    Still: mean number of false steps (a percentage is not defined there)."""
    ok = df[df["error"] == ""]
    moving = ok[ok["true_steps"] > 0].pivot_table(index="activity", columns="position",
                                                  values="abs_err_pct", aggfunc="mean")
    still = ok[ok["true_steps"] == 0].pivot_table(index="activity", columns="position",
                                                  values="false_steps", aggfunc="mean")
    still.index = [a + " (false steps)" for a in still.index]
    rows = [a for a in C.ACTIVITIES if a != "still"]
    table = pd.concat([moving.reindex(rows), still])
    return table.reindex(columns=C.POSITIONS).round(2)


def check_goals(df):
    """Print the team targets from the plan (Section 1) as pass/fail lines."""
    ok = df[df["error"] == ""]
    hp = ok[(ok["activity"] == "walk") & ok["position"].isin(["hand", "pocket"])]
    still = ok[ok["true_steps"] == 0]
    goals = [
        ("Hand + pocket walking: mean step error < 5 %", hp["abs_err_pct"].mean(), lambda v: v < 5, "%"),
        ("Hand + pocket walking: mean |cadence error| <= 5 steps/min",
         hp["cad_err"].abs().mean(), lambda v: v <= 5, " steps/min"),
        ("Still: fewer than 5 false steps (worst file)", still["false_steps"].max(), lambda v: v < 5, " steps"),
    ]
    print("\nTeam targets")
    for text, v, test, unit in goals:
        mark = "  -  " if pd.isna(v) else ("PASS " if test(v) else "FAIL ")
        print(f"  {mark} {text}: " + ("no data" if pd.isna(v) else f"{v:.2f}{unit}"))
    failed = df[df["error"] != ""]
    for _, row in failed.iterrows():
        print(f"  ERROR  {row['file']}: {row['error']}")


def plot_errors(df, path):
    """Signed step error of every moving recording, grouped by activity, colored by position."""
    import matplotlib.pyplot as plt
    ok = df[(df["error"] == "") & (df["true_steps"] > 0)].copy()
    order = {a: i for i, a in enumerate(C.ACTIVITIES)}
    pos = {p: i for i, p in enumerate(C.POSITIONS)}
    ok = ok.sort_values(by=["activity", "position", "file"],
                        key=lambda s: s.map(order) if s.name == "activity" else
                        (s.map(pos) if s.name == "position" else s))
    fig, ax = plt.subplots(figsize=(10, 4))
    x = np.arange(len(ok))
    ax.bar(x, ok["err_pct"], width=0.7, color=[COLORS.get(p, "0.5") for p in ok["position"]],
           edgecolor="white", linewidth=1)
    ax.axhline(0, color="0.3", lw=0.8)
    ax.axhspan(-5, 5, color="0.94", zorder=0, label="±5 % target")
    ax.set_xticks(x, [f.replace(".csv", "") for f in ok["file"]], rotation=60, ha="right", fontsize=8)
    lim = max(10, np.ceil(ok["err_pct"].abs().max() / 5) * 5 + 5)   # symmetric axis, room above ±5 %
    ax.set_ylim(-lim, lim)
    ax.set_ylabel("Step error (%)")
    ax.set_title("Signed step error per recording (+ = counted too many)")
    for p, c in COLORS.items():
        ax.bar(0, 0, color=c, label=p)                      # legend entries only
    ax.legend(loc="upper left", ncol=4, frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_failure(r, title, path):
    """Report Section 7: one figure per failed recording, filtered signal + peaks next to the spectrum."""
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.5), gridspec_kw={"width_ratios": [2, 1]})
    y, pk = np.asarray(r["filtered"]), np.asarray(r["peaks"], dtype=int)
    t = C.TRIM_S + np.arange(len(y)) / C.FS
    a1.plot(t, y, lw=0.8, color="#257de0")
    if len(pk):
        a1.plot(t[pk], y[pk], "v", color="#d93025", ms=4, label=f"{len(pk)} peaks")
        a1.legend(loc="upper right", frameon=False)
    a1.set_xlabel("Time (s)"); a1.set_ylabel("Acceleration (m/s²)"); a1.set_title(title)
    m = r["f"] <= 6
    a2.plot(r["f"][m], r["P"][m] / r["P"][m].max(), lw=1, color="#257de0")
    a2.axvline(r["f_step"], color="#d93025", ls="--", lw=1, label=f"f_step = {r['f_step']:.2f} Hz")
    a2.set_xlabel("Frequency (Hz)"); a2.set_ylabel("Normalized power"); a2.legend(frameon=False)
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run_sweep(df, details):
    """Experiment 3: mean absolute step error (%) for every (cut-off, prominence) pair,
    on all moving recordings. Also saves the filter frequency response."""
    from steps import parameter_sweep, plot_filter_response
    records = [(details[f]["signal"], details[f]["f_step"], n)
               for f, n in zip(df["file"], df["true_steps"]) if f in details]
    table = parameter_sweep(records)              # {(cut-off, prominence): error %}
    sweep = pd.Series(table).unstack()            # rows: cut-off, columns: prominence
    sweep.index.name = "cut-off (Hz)"
    sweep.columns.name = "prominence factor"
    sweep.round(2).to_csv(os.path.join(C.RESULTS_DIR, "parameter_sweep.csv"))
    plot_filter_response(path=os.path.join(C.RESULTS_DIR, "filter_response.png"))
    print("\nParameter sweep: mean absolute step error (%)\n")
    print(sweep.round(2).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--worst", type=int, default=C.WORST_K, help="number of worst recordings to plot")
    ap.add_argument("--sweep", action="store_true", help="also run the parameter sweep (Experiment 3)")
    a = ap.parse_args()

    os.makedirs(os.path.join(C.RESULTS_DIR, "worst"), exist_ok=True)
    df, details = evaluate_all()
    df.round(2).to_csv(os.path.join(C.RESULTS_DIR, "per_recording.csv"), index=False)
    summary = summary_table(df)
    summary.to_csv(os.path.join(C.RESULTS_DIR, "summary.csv"))
    plot_errors(df, os.path.join(C.RESULTS_DIR, "error_plot.png"))

    # Worst recordings: largest absolute step error first (still files: false steps count as %)
    bad = df[df["error"] == ""].copy()
    bad["badness"] = bad["abs_err_pct"].fillna(bad["false_steps"])
    worst = bad.sort_values("badness", ascending=False).head(a.worst)
    for _, row in worst.iterrows():
        name = row["file"].replace(".csv", "")
        plot_failure(details[row["file"]], f"{name}: {row['est_steps']} / {row['true_steps']} steps",
                     os.path.join(C.RESULTS_DIR, "worst", name + ".png"))

    pd.set_option("display.width", 160)
    print(df[["file", "true_steps", "est_steps", "err_pct", "cad_spectrum", "cad_peaks",
              "cad_err", "mismatch"]].round(1).to_string(index=False))
    print("\nMean absolute step error (%) / false steps for still:\n")
    print(summary.to_string())
    print("\nWorst recordings:", ", ".join(worst["file"]))
    check_goals(df)
    if a.sweep:
        run_sweep(df, details)
    print(f"\nTables and figures saved to {C.RESULTS_DIR}/")
