# steps.py — Low-pass filtering and step counting
# Input : s      -> preprocessed signal (m/s²)
#         fs     -> sampling frequency (Hz)
#         f_step -> step frequency from cadence.py (Hz)
# Output: n_steps, peak indices, filtered signal

import numpy as np
from scipy.signal import butter, filtfilt, find_peaks, freqz
import config as C


def cutoff_for(f_step):
    """Cut-off frequency chosen from the step frequency: max(3, min(5, 1.6 × f_step)) Hz."""
    return max(C.CUTOFF_MIN, min(C.CUTOFF_MAX, C.CUTOFF_FACTOR * f_step))


def lowpass(x, fs, fc, order=C.FILTER_ORDER):
    """Butterworth low-pass filter applied with filtfilt (zero phase).
    filtfilt filters the signal forwards and backwards: there is no phase shift,
    so the peaks stay at their original times."""
    b, a = butter(order, fc / (fs / 2), btype="low")
    return filtfilt(b, a, x)


def count_steps(s, fs=C.FS, f_step=None, fc=None, prom_factor=None):
    """Stillness gate -> low-pass filter -> peak detection.
    fc and prom_factor are only for the parameter sweep; normally they come from config."""
    s = np.asarray(s, dtype=float)
    if not f_step or f_step <= 0:
        f_step = C.DEFAULT_F_STEP

    # 1) Stillness gate: if the signal is very small, there are no steps
    if np.std(s) < C.STILL_STD:
        return 0, np.array([], dtype=int), s

    # 2) Low-pass filter
    if fc is None:
        fc = cutoff_for(f_step)
    y = lowpass(s, fs, fc)

    # 3) Peak detection with a minimum time between peaks and a minimum prominence
    min_dist_s = max(C.MIN_DIST_FLOOR, C.MIN_DIST_FACTOR / f_step)
    pf = C.PROM_FACTOR if prom_factor is None else prom_factor
    peaks, _ = find_peaks(y,
                          distance=max(1, int(round(min_dist_s * fs))),
                          prominence=pf * np.std(y))
    return len(peaks), peaks, y


def step_error(n_est, n_true):
    """Signed step error (%). For a still recording (n_true = 0) returns the number of false steps."""
    if n_true == 0:
        return n_est
    return 100.0 * (n_est - n_true) / n_true


def parameter_sweep(records, cutoffs=(2.5, 3, 4, 5), proms=(0.3, 0.5, 0.8), fs=C.FS):
    """Table for Experiment 3. records: [(s, f_step, n_true), ...]
    Returns the mean absolute error (%) for each (cut-off, prominence) pair."""
    table = {}
    for fc in cutoffs:
        for pf in proms:
            errs = [abs(step_error(count_steps(s, fs, f, fc=fc, prom_factor=pf)[0], n))
                    for s, f, n in records if n > 0]
            table[(fc, pf)] = float(np.mean(errs))
    return table


def plot_filter_response(fs=C.FS, cutoffs=(3, 4, 5), path=None):
    """Frequency response of the filter (report, Experiment 3)."""
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for fc in cutoffs:
        b, a = butter(C.FILTER_ORDER, fc / (fs / 2), btype="low")
        w, h = freqz(b, a, worN=4096, fs=fs)
        # filtfilt applies the filter twice, so the magnitude response is |H|²
        ax.plot(w, 20 * np.log10(np.maximum(np.abs(h) ** 2, 1e-12)), label=f"fc = {fc} Hz")
    ax.axvspan(1.5, 3.0, color="0.92", zorder=0, label="Walking/running step band")
    ax.set_xlim(0, 15); ax.set_ylim(-80, 5)
    ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("Magnitude (dB)")
    ax.set_title("4th-order Butterworth applied with filtfilt (|H|²)")
    ax.legend(); fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150); plt.close(fig)
    return fig


def plot_peaks(s, y, peaks, fs=C.FS, title="", path=None):
    """Preprocessed and filtered signal with the detected peaks marked (report, Experiment 3)."""
    import matplotlib.pyplot as plt
    t = np.arange(len(s)) / fs
    fig, ax = plt.subplots(figsize=(9, 3.5))
    ax.plot(t, s, color="0.75", lw=0.8, label="Preprocessed signal")
    ax.plot(t, y, color="C0", lw=1.2, label="Filtered")
    ax.plot(t[peaks], y[peaks], "v", color="C3", ms=5, label=f"Peaks ({len(peaks)})")
    ax.set_xlabel("Time (s)"); ax.set_ylabel("Acceleration (m/s²)")
    ax.set_title(title); ax.legend(loc="upper right"); fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150); plt.close(fig)
    return fig
