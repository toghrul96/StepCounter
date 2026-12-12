# Plots one recording: raw axes, magnitude, and gravity-removed signal.
# Also prints a short summary of the sampling times.
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import config

from loader import load_phyphox, resample
from preprocess import magnitude, preprocess


def sampling_summary(t):
    """Look at the time gaps between samples in the ORIGINAL file.

    Returns: average sampling rate (Hz), largest gap (s)
    """
    # gaps[i] = time between sample i and sample i+1
    gaps = np.diff(t) # diff returns the differences between consecutive values. n samples has n−1 gaps

    avg_rate = 1 / np.mean(gaps)   # 1 seconds / seconds per sample = samples per second
    largest_gap = np.max(gaps)     # the longest pause between two samples

    return (avg_rate, largest_gap)


def plot_recording(path, out_dir="results", fs=config.FS, trim_s=config.TRIM_S):
    """Plot one recording and save the figure as a PNG in out_dir.

    Returns: path of the saved figure
    """
    # --- 1) Read the file and put the 3 axes on the same grid (fs from config) ---
    t, ax, ay, az = load_phyphox(path)
    t_u, ax_u = resample(t, ax, fs)
    _, ay_u = resample(t, ay, fs)
    _, az_u = resample(t, az, fs)

    # --- 2) Compute the signals we want to draw ---
    m = magnitude(ax_u, ay_u, az_u)        # full length, gravity still inside
    s = preprocess(ax_u, ay_u, az_u, fs, trim_s)   # trimmed, gravity removed

    # Time axes. We start all of them at 0 seconds.
    t_raw = t - t[0]
    t_m = t_u - t_u[0]
    # s starts after the trimmed part, so its time starts at trim_s
    # np.arange(len(s)) -> [0, 1, 2, ...] sample indices, starting from zero
    # /fs               -> index -> seconds (each sample is 1/fs s apart)
    # +trim_s           -> shift start to real time (only front trim moves the
    #                    start; back trim just shortens len(s), so only ONE
    #                    trim_s is added)
    t_s = trim_s + np.arange(len(s)) / fs

    # --- 3) Draw 3 graphs, one under the other, sharing the same time axis ---
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)

    # Graph 1: raw x, y, z
    axes[0].plot(t_raw, ax, label="x", linewidth=0.8)
    axes[0].plot(t_raw, ay, label="y", linewidth=0.8)
    axes[0].plot(t_raw, az, label="z", linewidth=0.8)
    axes[0].set_ylabel("Acceleration ($m/s^2$)")
    axes[0].set_title("Raw axes")
    axes[0].legend(loc="upper right")

    # Graph 2: magnitude (gravity is still inside, so it sits around 9.8)
    axes[1].plot(t_m, m, color="tab:green", linewidth=0.8)
    # Dashed lines show the parts that will be cut (first and last trim_s seconds)
    axes[1].axvline(trim_s, color="gray", linestyle="--")
    axes[1].axvline(t_m[-1] - trim_s, color="gray", linestyle="--")
    axes[1].set_ylabel("Magnitude ($m/s^2$)")
    axes[1].set_title("Magnitude (dashed lines: trimmed parts)")

    # Graph 3: after trimming and removing gravity (mean is 0)
    axes[2].plot(t_s, s, color="tab:red", linewidth=0.8)
    axes[2].set_ylabel("Acceleration ($m/s^2$)")
    axes[2].set_xlabel("Time (s)")
    axes[2].set_title("Gravity removed")

    fig.tight_layout()

    # --- 4) Save the figure. The file name comes from the CSV name. ---
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(path))[0]

    base = os.path.join(out_dir, name + "_signals")
    out_path = base + ".png"

    fig.savefig(out_path, dpi=150)
    plt.close(fig)

    return out_path


# Quick test: python plot_signals.py data/raw/ceng1_pocket_walk_01.csv
#         or: python plot_signals.py walk   (every file with "walk" in the name)
#         or: python plot_signals.py all    (every CSV in data/raw)
if __name__ == "__main__":
    from recordings import recordings

    # Check that the user provided a path to a CSV file, or keywords
    if len(sys.argv) < 2:
        print("Usage: python plot_signals.py <path-to-csv | all | keywords>")
        sys.exit(1)

    for path in recordings(sys.argv[1:]):
        # Sampling summary
        t, ax, ay, az = load_phyphox(path)
        avg_rate, largest_gap = sampling_summary(t)

        saved = plot_recording(path, fs=config.FS, trim_s=config.TRIM_S)

        print("===========================================\n")
        print("File:", os.path.basename(path))
        print("\n-------------------------------------------\n")
        print("Average sampling rate (Hz):", round(float(avg_rate), 1))
        print("\n-------------------------------------------\n")
        print("Largest gap between samples (s):", round(float(largest_gap), 4))
        print("\n-------------------------------------------\n")
        print("Figure saved to:", saved)
        print("\n===========================================")