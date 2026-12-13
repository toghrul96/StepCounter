# stepcounter.py: command-line step counter (CENG-2)
# Usage: python stepcounter.py <path-to-csv | all | keywords> [--true N] [--plot]
import argparse, os, sys
import numpy as np
import config as C
from loader import load_phyphox, resample
from preprocess import preprocess
from cadence import estimate_cadence, plot_spectrum
from steps import count_steps


def analyze(path):
    """Runs the whole pipeline on one CSV and returns a dict of results."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    if os.path.getsize(path) == 0:
        raise ValueError(f"File is empty: {path}")

    try:
        t, ax, ay, az = load_phyphox(path)
    except UnicodeDecodeError:
        raise ValueError(f"Not a text/CSV file: {path}")
    duration = t[-1] - t[0]
    if duration < C.MIN_DURATION_S:
        raise ValueError(f"Recording too short ({duration:.1f} s, need at least {C.MIN_DURATION_S} s)")

    # all 3 axes onto the same 100 Hz grid
    _, ax_u = resample(t, ax, C.FS)
    _, ay_u = resample(t, ay, C.FS)
    _, az_u = resample(t, az, C.FS)

    s = preprocess(ax_u, ay_u, az_u, C.FS, C.TRIM_S)           # CENG-1
    f_step, spm, f, P = estimate_cadence(s, C.FS)              # EE-1
    n_steps, peaks, filt = count_steps(s, C.FS, f_step)        # EE-2

    # Cadence from the peaks: time from the FIRST to the LAST peak.
    # n peaks = n-1 step periods. Does not depend on how long the person
    # waited still inside the trimmed signal.
    if len(peaks) >= 2:
        span = (peaks[-1] - peaks[0]) / C.FS                   # seconds
        cadence_peaks = 60.0 * (len(peaks) - 1) / span
    else:
        cadence_peaks = float("nan")                           # still recording: no cadence
    return {"steps": int(n_steps), "f_step": f_step,
            "cadence_spectrum": spm,
            "cadence_peaks": cadence_peaks,
            "duration": duration, "signal": s, "filtered": filt,
            "peaks": peaks, "f": f, "P": P}


def save_plots(r, path):
    """--plot: saves the spectrum and the filtered signal with peaks to results/."""
    import matplotlib.pyplot as plt
    os.makedirs("results", exist_ok=True)
    name = os.path.splitext(os.path.basename(path))[0]
    plot_spectrum(r["f"], r["P"], r["f_step"], title=name,
                  path=f"results/{name}_spectrum.png")
    filt, pk = np.asarray(r["filtered"]), np.asarray(r["peaks"], dtype=int)
    tt = C.TRIM_S + np.arange(len(filt)) / C.FS
    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(tt, filt, lw=0.8)
    if len(pk):
        ax.plot(tt[pk], filt[pk], "rv", label="steps")
        ax.legend()
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Acceleration (m/s²)")
    fig.tight_layout()
    fig.savefig(f"results/{name}_peaks.png", dpi=150)
    plt.close(fig)


# Usage: python stepcounter.py data/raw/ceng1_pocket_walk_01.csv --true 100 --plot
#    or: python stepcounter.py walk   (every walking file, real counts from the manifest)
#    or: python stepcounter.py all
if __name__ == "__main__":
    from recordings import recordings, load_manifest

    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", help="CSV path, 'all', or keywords (walk, pocket run, ...)")
    ap.add_argument("--true", type=int, help="real step count (one file only)")
    ap.add_argument("--plot", action="store_true", help="save graphs to results/")
    a = ap.parse_args()

    paths = recordings(a.files)
    if a.true is not None and len(paths) > 1:
        sys.exit("Error: --true works with one file only. In batch mode the real counts come from the manifest.")

    # Real step counts from the manifest (file name -> real steps)
    manifest = load_manifest()

    for path in paths:
        name = os.path.basename(path)
        print("===========================================\n")
        print("File:", name)
        print("\n-------------------------------------------\n")
        try:
            r = analyze(path)
        except (FileNotFoundError, ValueError) as e:
            # One bad file must not stop the others
            print("Error:", e)
            print("\n===========================================")
            continue

        no_walk = r['steps'] == 0
        spec  = "-" if no_walk else f"{r['cadence_spectrum']:.1f} steps/min"
        peaks = "-" if no_walk else f"{r['cadence_peaks']:.1f} steps/min"

        print(f"Steps:               {r['steps']}")
        print(f"Cadence (spectrum):  {spec}")
        print(f"Cadence (peaks):     {peaks}")
        print(f"Duration:            {r['duration']:.1f} s")

        # --true wins; otherwise use the manifest
        true_n = a.true if a.true is not None else manifest.get(name)
        if true_n is not None and true_n > 0:
            print(f"Real steps:          {true_n}")
            print(f"Step error:          {100*(r['steps']-true_n)/true_n:+.1f} %")
        if a.plot:
            save_plots(r, path)
            print("Plots saved to results/")
        print("\n===========================================")
