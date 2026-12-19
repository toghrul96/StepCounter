# experiment2.py: figures and tables for Experiment 2 and the cadence-mismatch note (EE-1)
# Usage: python experiment2.py      (needs data/raw/ and data/manifest.csv)
# Output (all in results/):
#   exp2_spectra.png         spectra: hand, pocket, bag, running
#   exp2_harmonic_rule.png   half-frequency problem, before and after the harmonic rule
#   exp2_short_recording.png, exp2_short_recording.csv   effect of the recording length
#   exp2_mismatch.png        pace over time and spectrum of the two mismatch recordings
#   exp2_cadence.csv         estimated and reference cadence of every moving recording
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config as C
from cadence import spectrum, estimate_cadence
from evaluate import evaluate_all
from loader import load_phyphox, resample
from stepcounter import analyze

BLUE, RED, ORANGE, GRAY = "#257de0", "#d93025", "#f47230", "0.45"


def raw_peak(s):
    """Largest peak in the search band WITHOUT the harmonic rule (Hz)."""
    f, P = spectrum(s)
    band = (f >= C.CADENCE_BAND[0]) & (f <= C.CADENCE_BAND[1])
    return f[band][np.argmax(P[band])]


def get(name):
    return analyze(os.path.join(C.RAW_DIR, name + ".csv"))


def save(fig, name):
    for a in fig.axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(C.RESULTS_DIR, name), dpi=200)
    plt.close(fig)


def draw_spectrum(ax, f, P, title, color=BLUE):
    m = f <= 6
    ax.axvspan(*C.CADENCE_BAND, color="0.95", zorder=0)
    ax.plot(f[m], P[m] / P[(f >= 0.5) & (f <= 4)].max(), color=color, lw=1.2)
    ax.set_xlim(0, 6); ax.set_ylim(0, 1.25)
    ax.set_title(title, fontsize=10)


def fig_spectra():
    files = [("ee1_hand_walk_01", "Hand, walking"), ("ee1_pocket_walk_01", "Pocket, walking"),
             ("ee1_bag_walk_01", "Bag, walking"), ("ee1_pocket_run_01", "Pocket, running")]
    fig, axes = plt.subplots(2, 2, figsize=(9, 5), sharex=True, sharey=True)
    for ax, (name, title) in zip(axes.flat, files):
        r = get(name)
        draw_spectrum(ax, r["f"], r["P"], title)
        ax.axvline(r["f_step"], color=RED, ls="--", lw=1)
        ax.text(r["f_step"] + 0.12, 1.08, f"{r['f_step']:.2f} Hz = {60 * r['f_step']:.0f} steps/min", fontsize=9)
    for ax in axes[1]: ax.set_xlabel("Frequency (Hz)")
    for ax in axes[:, 0]: ax.set_ylabel("Normalized power")
    save(fig, "exp2_spectra.png")


def fig_harmonic_rule(name="ee1_pocket_stairs_01"):
    """z axis alone: the stride frequency wins. The rule moves the estimate to the step frequency."""
    t, _, _, az = load_phyphox(os.path.join(C.RAW_DIR, name + ".csv"))
    n = int(C.TRIM_S * C.FS)
    z = resample(t, az)[1][n:-n]
    z = z - z.mean()
    before = raw_peak(z)
    after, _, f, P = estimate_cadence(z)
    r = get(name)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    draw_spectrum(a1, f, P, "z axis only")
    a1.axvline(before, color=ORANGE, ls=":", lw=1.5)
    a1.axvline(after, color=RED, ls="--", lw=1)
    a1.text(before - 0.08, 1.08, f"before:\n{before:.2f} Hz", ha="right", fontsize=9)
    a1.text(after + 0.12, 1.08, f"after:\n{after:.2f} Hz", fontsize=9)
    draw_spectrum(a2, r["f"], r["P"], "Magnitude (used by the program)")
    a2.axvline(r["f_step"], color=RED, ls="--", lw=1)
    a2.text(r["f_step"] + 0.12, 1.12, f"{r['f_step']:.2f} Hz, rule not needed", fontsize=9)
    a1.set_ylabel("Normalized power")
    for a in (a1, a2): a.set_xlabel("Frequency (Hz)")
    save(fig, "exp2_harmonic_rule.png")
    print(f"Harmonic rule, {name}, z axis: {60 * before:.1f} -> {60 * after:.1f} steps/min "
          f"(magnitude: {60 * r['f_step']:.1f})")


def short_recording(name="ee1_hand_walk_01"):
    """Cut windows out of one walk (first to last peak) and look at the spectrum of each window."""
    r = get(name)
    s = r["signal"][r["peaks"][0]:r["peaks"][-1]]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    rows = []
    for T, color in ((5, None), (10, ORANGE), (20, "#00b894"), (None, BLUE)):
        W = len(s) if T is None else T * C.FS
        est = [60 * raw_peak(s[i:i + W] - s[i:i + W].mean()) for i in range(0, len(s) - W + 1, C.FS)]
        rows.append({"length_s": round(W / C.FS, 1), "windows": len(est), "df_hz": round(C.FS / W, 4),
                     "df_steps_min": round(60 * C.FS / W, 1), "min": round(min(est), 1), "max": round(max(est), 1)})
        if color:
            i = (len(s) - W) // 2
            f, P = spectrum(s[i:i + W] - s[i:i + W].mean())
            m = (f >= 1) & (f <= 2.5)
            ax.plot(f[m], P[m] / P[m].max(), color=color, lw=1.5, label=f"T = {W / C.FS:.0f} s")
    ax.set_xlim(1, 2.5); ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("Normalized power")
    ax.legend(frameon=False)
    save(fig, "exp2_short_recording.png")
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(C.RESULTS_DIR, "exp2_short_recording.csv"), index=False)
    print("\nEffect of the recording length,", name); print(df.to_string(index=False))


def even_strides(s, peaks):
    """Stretch the time axis so that every stride (2 steps) lasts equally long.
    Pace changes disappear, a left/right difference inside the stride stays."""
    k = peaks[::2]
    L = np.mean(np.diff(k))
    grid = np.arange(0, (len(k) - 1) * L)
    w = np.interp(np.interp(grid, np.arange(len(k)) * L, k), np.arange(len(s)), s)
    return w - w.mean(), 120 * C.FS / L


def mismatch(n=10):
    fig, axes = plt.subplots(2, 2, figsize=(9.5, 5.4), gridspec_kw={"width_ratios": [1.5, 1]})
    print("\nMismatch recordings")
    for row, name in zip(axes, ("ceng1_pocket_run_01", "ceng1_pocket_stairs_01")):
        r = get(name)
        pk = r["peaks"]
        pace = 60 * n * C.FS / (pk[n:] - pk[:-n])
        tm = C.TRIM_S + (pk[n:] + pk[:-n]) / 2 / C.FS
        row[0].plot(tm, pace, color=BLUE, lw=1.5, label=f"pace over {n} steps")
        row[0].axhline(r["cadence_spectrum"], color=RED, ls="--", lw=1, label=f"spectrum: {r['cadence_spectrum']:.1f}")
        row[0].axhline(r["cadence_peaks"], color=GRAY, ls=":", lw=1.5, label=f"peaks: {r['cadence_peaks']:.1f}")
        row[0].set_ylim(80, 150); row[0].set_ylabel("Cadence (steps/min)"); row[0].set_title(name, fontsize=10)
        row[0].legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
        draw_spectrum(row[1], r["f"], r["P"], "Spectrum")
        row[1].axvline(r["f_step"], color=RED, ls="--", lw=1)
        row[1].text(r["f_step"] + 0.12, 1.12, f"{r['f_step']:.2f} Hz", fontsize=9)
        w, mean = even_strides(r["signal"], pk)
        d = np.diff(pk) / C.FS
        print(f"  {name}: spectrum {r['cadence_spectrum']:.1f}, peaks {r['cadence_peaks']:.1f}, "
              f"pace {pace.min():.0f}-{pace.max():.0f}; with even strides: spectrum {60 * raw_peak(w):.1f}, "
              f"mean {mean:.1f}; lag-1 correlation of step intervals {np.corrcoef(d[:-1], d[1:])[0, 1]:+.2f}")
    axes[1, 0].set_xlabel("Time (s)"); axes[1, 1].set_xlabel("Frequency (Hz)")
    save(fig, "exp2_mismatch.png")


if __name__ == "__main__":
    os.makedirs(C.RESULTS_DIR, exist_ok=True)
    fig_spectra()
    fig_harmonic_rule()
    short_recording()
    mismatch()

    df, details = evaluate_all()
    df = df[df["true_steps"] > 0].copy()
    df["raw_peak_hz"] = [raw_peak(details[f]["signal"]) for f in df["file"]]
    cols = ["file", "position", "activity", "raw_peak_hz", "cad_spectrum", "cad_true", "cad_err"]
    df[cols].round(3).to_csv(os.path.join(C.RESULTS_DIR, "exp2_cadence.csv"), index=False)
    print("\nMean |cadence error| (steps/min)")
    print(df.assign(e=df["cad_err"].abs()).groupby(["activity", "position"])["e"].mean().round(1).to_string())
    print(f"\nLargest peaks: {df['raw_peak_hz'].min():.2f}-{df['raw_peak_hz'].max():.2f} Hz; "
          f"below {C.HARM_MAX_F} Hz: {(df['raw_peak_hz'] < C.HARM_MAX_F).sum()} of {len(df)} recordings")
