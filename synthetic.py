import os
import numpy as np
import config as C

def make_synthetic(duration=60, f_step=1.8, fs=C.FS, noise=0.3, seed=0):
    """Fake phone recording: 5 s still, walking, 5 s still."""
    rng = np.random.default_rng(seed)
    t = np.arange(0, duration, 1 / fs)
    t = np.sort(t + rng.uniform(-0.004, 0.004, t.size))   # irregular timestamps
    t = t[rng.random(t.size) > 0.02]                      # ~2% dropped samples
    walking = (t >= C.TRIM_S) & (t < duration - C.TRIM_S)
    s = 3.0 * np.sin(2 * np.pi * f_step * t) * walking
    az = 9.81 + s + rng.normal(0, noise, t.size)
    ax = rng.normal(0, noise, t.size)
    ay = rng.normal(0, noise, t.size)
    true_steps = round(f_step * (duration - 2 * C.TRIM_S))
    return t, ax, ay, az, true_steps

def save_csv(path, t, ax, ay, az):
    """Writes a phyphox-style CSV (comma separated, decimal point)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    header = "Time (s),Acceleration x (m/s^2),Acceleration y (m/s^2),Acceleration z (m/s^2)"
    np.savetxt(path, np.column_stack([t, ax, ay, az]),
               delimiter=",", header=header, comments="", fmt="%.6f")

if __name__ == "__main__":
    f_step = 1.8
    t, ax, ay, az, n = make_synthetic(f_step=f_step)
    out = "data/synthetic/synthetic_test.csv"
    save_csv(out, t, ax, ay, az)
    print(f"Saved {out}: {t.size} samples")
    print(f"True steps = {n}, true cadence = {60*f_step:.0f} steps/min")
