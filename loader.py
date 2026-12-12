# Reads a phyphox CSV file and returns time and the 3 acceleration axes.
import numpy as np
import pandas as pd
import config


def find_column(df, axis):
    """Find the column of one axis ('x', 'y' or 'z') by its name.
    phyphox names it like: 'Acceleration x (m/s^2)'."""

    # Go through every column header in the table, one at a time to see if it contains the axis we are looking for.
    for col in df.columns:
        name = col.lower()
        if "acceleration " + axis in name:
            return col # Return the column name if we found it
        
    # If the loop finished without finding anything, the column is missing.
    # Crash with a clear message, and list all columns that DO exist
    raise ValueError("Could not find the acceleration " + axis + " column. "
                     "Columns in file: " + str(list(df.columns)))


def load_phyphox(path):
    """Read a phyphox CSV file.

    Returns: t, ax, ay, az  (numpy arrays, time in s, acceleration in m/s^2)
    """
    # 1) Look at the first line to see if the file uses ',' or ';'
    with open(path, encoding="utf-8-sig") as f:
        first_line = f.readline()
    if first_line.count(";") > first_line.count(","):
        sep = ";"
    else:
        sep = ","

    # 2) Read everything as text first
    # We read the data raw first and clean it deliberately to maintain control and avoid mysterious bugs.
    df = pd.read_csv(path, sep=sep, dtype=str, encoding="utf-8-sig")
    if len(df) == 0:
        raise ValueError("The file is empty: " + str(path))

    # 3) If the file uses ';' as the separator, it probably also uses a decimal
    # comma like "9,78" instead of "9.78".
    # Sweep through every column and replace every ',' with a '.'
    if sep == ";":
        # Change it to a dot so Python can read it as a number.
        df = df.apply(lambda col: col.str.replace(",", ".", regex=False))

    # 4) Find the columns we need
    time_col = None
    for col in df.columns:
        if "time" in col.lower():
            time_col = col
            break
    if time_col is None:
        raise ValueError("Could not find the time column.")

    x_col = find_column(df, "x")
    y_col = find_column(df, "y")
    z_col = find_column(df, "z")

    # 5) Turn text into numbers (bad values become NaN)
    data = pd.DataFrame({
        # errors="coerce" means that if the text cannot be converted to a number, it will become NaN
        "t": pd.to_numeric(df[time_col], errors="coerce"), 
        "ax": pd.to_numeric(df[x_col], errors="coerce"),
        "ay": pd.to_numeric(df[y_col], errors="coerce"),
        "az": pd.to_numeric(df[z_col], errors="coerce"),
    })

    # 6) Clean the data
    data = data.dropna()                      # remove broken rows with NaN values
    data = data.sort_values("t")              # sort by time (ascending), time must go forward
    data = data.drop_duplicates(subset="t")   # remove repeated timestamps

    if len(data) < 2:
        raise ValueError("Not enough valid data in file: " + str(path))

    return (data["t"].to_numpy(), data["ax"].to_numpy(),
            data["ay"].to_numpy(), data["az"].to_numpy())

def resample(t, x, fs=config.FS):
    """Resample one signal onto an evenly spaced time grid.

    Phones record at slightly uneven time gaps (e.g. 0.0102 s, 0.0198 s, ...).
    Many analysis tools need perfectly even gaps (e.g. 0.01 s).
    This function fixes that by putting the signal on a clean grid.

    Example: fs (sampling frequency)=100 means the new grid has one sample every 0.01 s.

    Returns:
        t_u : new time axis with even steps of 1/fs seconds
        x_u : the original signal, interpolated onto t_u
    """
    # Build a clean time axis from start to end of the original data.
    # For fs=100 the step is 0.01 s, so t_u = [0.00, 0.01, 0.02, 0.03, ...]
    t_u = np.arange(t[0], t[-1], 1 / fs)

    # Linear interpolation
    # Estimate signal at new times: connect old points with straight lines,
    # and read the value at the new times.
    x_u = np.interp(t_u, t, x)

    return (t_u, x_u)


# Quick test: python loader.py data/raw/ceng1_pocket_walk_01.csv
#         or: python loader.py walk   (every file with "walk" in the name)
#         or: python loader.py all    (every CSV in data/raw)
if __name__ == "__main__":
    import sys
    from recordings import recordings
    import os

    # Check that the user provided a path to a CSV file, or keywords
    if len(sys.argv) < 2:
        print("Usage: python loader.py <path-to-csv | all | keywords>")
        sys.exit(1)

    for path in recordings(sys.argv[1:]):
        print("===========================================\n")
        print("File:", os.path.basename(path))
        print("\n-------------------------------------------\n")
        try:
            # Load the data and print some basic information
            t, ax, ay, az = load_phyphox(path)
            print("Number of samples:", len(t))
            print("\n-------------------------------------------\n")
            print("Duration (s):", round(t[-1] - t[0], 2))
            print("\n-------------------------------------------\n")
            # Average sampling rate (Hz) = number of gaps / total time spanned by the gaps
            # With n timestamps, there are only n − 1 gaps between them
            print("Average sampling rate (Hz):", round((len(t) - 1) / (t[-1] - t[0]), 2))
            print("\n-------------------------------------------\n")
            print("First row:", t[0], ax[0], ay[0], az[0])
            # Test resample on the x axis
            t_u, ax_u = resample(t, ax, config.FS)
            print("\n-------------------------------------------\n")
            print("Samples after resampling:", len(t_u))
            print("Time step (s):", round(t_u[1] - t_u[0], 4))
        except Exception as e:
            # One bad file must not stop the others, we want to see every failing file
            print("ERROR:", e)
        print("\n===========================================")