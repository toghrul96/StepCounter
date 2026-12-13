# All parameters of the project live here.

FS = 100                                                # Hz, the equal time grid we resample to
TRIM_S = 5                                              # seconds cut from the start and the end of each recording
NFFT = 65536                                             # Zero-padding size for a denser spectrum grid
CADENCE_BAND = (0.5, 4.0)                               # Search band (Hz) for the step frequency peak
HARM_MAX_F = 1.3                                        # If the peak is below this, check for a harmonic at 2×
HARM_SEARCH = 0.2                                       # Tolerance (Hz) around 2× to search for the harmonic
HARM_RATIO = 0.5                                        # If the power at 2× is more than this fraction of the peak, use 2×
MIN_DURATION_S = 10                                     # recordings shorter than this (s) are rejected
RAW_DIR = "data/raw"                                    # Folder with the raw phyphox recordings
SYNTHETIC_PATH = "data/synthetic/synthetic_test.csv"    # Where synthetic.py saves the fake recording

# Filter and step counting
FILTER_ORDER = 4                                    # Butterworth filter order
CUTOFF_MIN = 3.0                                    # Lower limit of the cut-off frequency (Hz)
CUTOFF_MAX = 5.0                                    # Upper limit of the cut-off frequency (Hz)
CUTOFF_FACTOR = 1.6                                 # cut-off = max(3, min(5, 1.6 × f_step))
MIN_DIST_FLOOR = 0.25                               # Lower limit of the minimum time between peaks (s)
MIN_DIST_FACTOR = 0.6                               # minimum time = max(0.25, 0.6 / f_step)
PROM_FACTOR = 0.5                                   # Minimum prominence = 0.5 × std(filtered signal)
STILL_STD = 0.3                                     # If std < 0.3 m/s², the phone is still -> 0 steps
DEFAULT_F_STEP = 1.8                                # Step frequency used if no cadence is given (Hz)

# Manifest: the table that lists every recording and its real step count
MANIFEST = "data/manifest.csv"        # path of the manifest file
MANIFEST_FILE_COL = "file"            # column: recording file name (for example ceng1_pocket_walk_01.csv)
MANIFEST_MEMBER_COL = "member"        # column: who recorded it (EE-1, EE-2, CENG-1, CENG-2, CENG-3)
MANIFEST_PHONE_COL = "phone"          # column: phone model used for the recording
MANIFEST_POSITION_COL = "position"    # column: where the phone was (hand, pocket, bag)
MANIFEST_ACTIVITY_COL = "activity"    # column: what the person did (walk, run, stairs, still)
MANIFEST_STEPS_COL = "true_steps"     # column: real step count counted by hand (0 for still)

# Evaluation (evaluate.py, CENG-3)
RESULTS_DIR = "results"                 # Folder for tables and figures made by evaluate.py
WORST_K = 5                             # How many of the worst recordings get a failure figure
CADENCE_MISMATCH = 5                    # Flag a recording if spectrum and peak cadence differ by more (steps/min)
POSITIONS = ["hand", "pocket", "bag"]               # Column order of the summary table
ACTIVITIES = ["walk", "run", "stairs", "still"]     # Row order of the summary table
