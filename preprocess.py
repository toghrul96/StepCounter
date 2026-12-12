# Turns the 3 resampled axes into one clean signal for the other modules.
import numpy as np
import config


def magnitude(ax, ay, az):
    """Combine the 3 axes into one number per sample.
    Formula: sqrt(ax^2 + ay^2 + az^2)
    The result does not depend on how the phone is turned."""
    return np.sqrt(ax**2 + ay**2 + az**2)


def preprocess(ax, ay, az, fs=config.FS, trim_s=config.TRIM_S):
    """Prepare the signal for cadence and step counting.

    Input: the 3 axes AFTER resampling (all the same length, fs samples per second).

    Steps:
      1) magnitude of the 3 axes
      2) cut trim_s seconds from the start and the end
         (the phone was standing still there)
      3) subtract the mean to remove gravity (about 9.8 m/s^2)

    Returns: s (numpy array, in m/s^2)
    """
    # 1) one signal from 3 axes
    m = magnitude(ax, ay, az)

    # 2) how many samples are trim_s seconds? (5 s * 100 Hz = 500 samples)
    n_trim = int(trim_s * fs)

    # A recording shorter than 2 * trim_s would become empty, so stop with a clear message
    if len(m) <= 2 * n_trim:
        raise ValueError("Recording is too short to trim " + str(trim_s) + " s from both ends.")

    # Keep everything except the first n_trim and the last n_trim samples
    m = m[n_trim : len(m) - n_trim]

    # 3) the mean of the signal is gravity, so removing it leaves only the motion
    s = m - np.mean(m)

    return s


# Quick test: python preprocess.py data/raw/ceng1_pocket_walk_01.csv
#         or: python preprocess.py walk   (every file with "walk" in the name)
#         or: python preprocess.py all    (every CSV in data/raw)
if __name__ == "__main__":
    import os
    import sys
    from loader import load_phyphox, resample
    from recordings import recordings

    # Check that the user provided a path to a CSV file, or keywords
    if len(sys.argv) < 2:
        print("Usage: python preprocess.py <path-to-csv | all | keywords>")
        sys.exit(1)

    for path in recordings(sys.argv[1:]):
        # Load the file, then put all 3 axes on the same grid (FS from config)
        t, ax, ay, az = load_phyphox(path)
        t_u, ax_u = resample(t, ax, config.FS)
        _, ay_u = resample(t, ay, config.FS)
        _, az_u = resample(t, az, config.FS)

        # Run the preprocessing and print some basic information
        s = preprocess(ax_u, ay_u, az_u, fs=config.FS, trim_s=config.TRIM_S)
        print("===========================================\n")
        print("File:", os.path.basename(path))
        print("\n-------------------------------------------\n")
        print("Samples after trimming:", len(s))
        print("\n-------------------------------------------\n")
        print("Mean (should be about 0):", round(float(np.mean(s)), 6))
        print("\n-------------------------------------------\n")
        print("Min / Max: " + str(round(float(s.min()), 2)) + " / " + str(round(float(s.max()), 2)))
        print("\n===========================================")