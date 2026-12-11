# All parameters of the project live here.

FS = 100                            # Hz, the equal time grid we resample to
TRIM_S = 5                          # seconds cut from the start and the end of each recording
NFFT = 65536                        # Zero-padding size for a denser spectrum grid
CADENCE_BAND = (0.5, 4.0)           # Search band (Hz) for the step frequency peak
HARM_MAX_F = 1.3                    # If the peak is below this, check for a harmonic at 2×
HARM_SEARCH = 0.2                   # Tolerance (Hz) around 2× to search for the harmonic
HARM_RATIO = 0.5                    # If the power at 2× is more than this fraction of the peak, use 2×
MIN_DURATION_S = 10                 # recordings shorter than this (s) are rejected