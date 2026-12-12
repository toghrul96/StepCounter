# cadence.py — Spectrum and cadence estimation
# Input : s  -> preprocessed signal (magnitude, trimmed, mean removed), m/s²
#         fs -> sampling frequency (Hz)
# Output: f_step (Hz), spm (steps/min), f (Hz), P (power spectrum)

import numpy as np
import config as C


def spectrum(s, fs=C.FS, nfft=C.NFFT):
    """One-sided power spectrum using a Hann-windowed FFT."""
    s = np.asarray(s, dtype=float)
    w = np.hanning(len(s))                  # Hann window: reduces spectral leakage
    n = max(nfft, len(s))                   # Zero-padding: draws the spectrum on a denser grid
    X = np.fft.rfft(s * w, n=n)             # (the true resolution is still Δf = 1/T)
    f = np.fft.rfftfreq(n, d=1.0 / fs)
    P = np.abs(X) ** 2
    return f, P


def freq_resolution(n_samples, fs=C.FS):
    """True frequency resolution Δf = fs/N = 1/T (Hz) and its value in steps/min."""
    df = fs / n_samples
    return df, 60 * df


def estimate_cadence(s, fs=C.FS):
    """Finds the step frequency from the largest spectral peak and applies the harmonic rule."""
    f, P = spectrum(s, fs)

    # 1) Largest peak inside the search band (0.5–4 Hz)
    band = (f >= C.CADENCE_BAND[0]) & (f <= C.CADENCE_BAND[1])
    i_peak = np.flatnonzero(band)[np.argmax(P[band])]
    f_peak, p_peak = f[i_peak], P[i_peak]

    # 2) Harmonic rule: in a pocket or bag the stride (left + right step) can dominate,
    #    so the largest peak appears at HALF the step frequency.
    #    If the peak is below 1.3 Hz and the power at twice its frequency is more than
    #    50 % of the peak power, the real step frequency is 2 × peak.
    f_step = f_peak
    if f_peak < C.HARM_MAX_F:
        near2 = np.abs(f - 2 * f_peak) <= C.HARM_SEARCH
        if np.any(near2) and P[near2].max() > C.HARM_RATIO * p_peak:
            f_step = f[near2][np.argmax(P[near2])]   # exact location of the peak near 2 × f

    spm = 60.0 * f_step                     # cadence (steps/min)
    return f_step, spm, f, P


def plot_spectrum(f, P, f_step=None, title="", path=None, fmax=6):
    """Spectrum plot (report, Experiment 2). Saves to a file if path is given."""
    import matplotlib.pyplot as plt
    m = f <= fmax
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.plot(f[m], P[m] / P[m].max(), lw=1.2)
    ax.axvspan(*C.CADENCE_BAND, color="0.92", zorder=0, label="Search band")
    if f_step is not None:
        ax.axvline(f_step, color="C3", ls="--",
                   label=f"f_step = {f_step:.2f} Hz ({60*f_step:.0f} steps/min)")
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Normalized power")
    ax.set_title(title)
    ax.legend(loc="upper right")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
        plt.close(fig)
    return fig


# Quick test: python cadence.py data/raw/ceng1_pocket_walk_01.csv
#         or: python cadence.py walk   (every file with "walk" in the name)
#         or: python cadence.py all    (every CSV in data/raw)
if __name__ == "__main__":
    import os
    import sys
    from loader import load_phyphox, resample
    from preprocess import preprocess
    from recordings import recordings

    if len(sys.argv) < 2:
        print("Usage: python cadence.py <path-to-csv | all | keywords>")
        sys.exit(1)

    for path in recordings(sys.argv[1:]):
        print("File:", os.path.basename(path))
        t, ax, ay, az = load_phyphox(path)
        _, ax_u = resample(t, ax)
        _, ay_u = resample(t, ay)
        _, az_u = resample(t, az)

        s = preprocess(ax_u, ay_u, az_u)
        f_step, spm, f, P = estimate_cadence(s)
        print("Step frequency (Hz):", round(float(f_step), 2))
        print("Cadence (steps/min):", round(float(spm), 1))
        print()