# Step Counter from the Phone's Accelerometer
 
Counts steps and estimates cadence (steps per minute) from [phyphox](https://phyphox.org/) accelerometer recordings. Cadence is found from the spectrum (FFT) and steps are counted with a low-pass filter and peak detection. The project also compares the result with hand-counted steps for different phone positions (hand, pocket, bag) and activities (walk, run, stairs, still).
 
## Pipeline
 
```mermaid
flowchart TD
  A[CSV file<br/>loader.py] --> B[Resample to 100 Hz<br/>loader.py]
  B --> C[Magnitude, trim 5 s each end, remove gravity<br/>preprocess.py]
  C --> D[Spectrum + cadence<br/>cadence.py]
  C --> E[Low-pass filter + peak detection<br/>steps.py]
  D -- "step freq sets cutoff & min peak distance" --> E
  D --> F[Steps + cadence<br/>stepcounter.py]
  E --> F
  F --> G[Compare all recordings vs real counts<br/>evaluate.py]
```
 
## Installation
 
Python 3.11 or newer.
 
```
pip install -r requirements.txt
```
 
## Usage
 
### Count steps in one recording or many (`stepcounter.py`)
 
It accepts a file path, the word `all`, or keywords.
 
```
python stepcounter.py data/raw/ceng1_pocket_walk_01.csv    # one file
python stepcounter.py walk                                 # every file with "walk" in its name
python stepcounter.py pocket walk                          # files that have ALL the keywords
python stepcounter.py ceng1                                # every file of one member
python stepcounter.py all                                  # every CSV in data/raw/
```
 
| Option | Meaning |
|---|---|
| `--true N` | Real step count for one file. Prints the step error. Works with one file only. |
| `--plot` | Saves the spectrum and the peaks figure to `results/`. |
 
Where the real step count comes from:
- With `--true N`, the given number is used.
- Without it, the program looks the file up in `data/manifest.csv`. This works for one file or for many files, so `python stepcounter.py walk` shows the error of every walking file. If a file is not in the manifest, no error line is printed.
- For still recordings (real count 0) the error in % is undefined, so only `Steps` is printed.
 
This lookup is a quick check. The full evaluation (tables and figures) is done by `evaluate.py`.
 
The program stops with a clear message if the file does not exist, is empty, is not a text file, or is shorter than 10 s. In batch mode, such a file prints its error and the next file is processed.
 
#### Example output
 
```
python stepcounter.py data/raw/ceng1_pocket_walk_01.csv
 
File: ceng1_pocket_walk_01.csv
Steps:               101
Cadence (spectrum):  92.9 steps/min
Cadence (peaks):     93.8 steps/min
Duration:            74.6 s
Real steps:          100
Step error:          +1.0 %
```
 
The two cadences are calculated differently:
- `Cadence (spectrum)` = 60 x step frequency from the FFT peak.
- `Cadence (peaks)` = 60 x (number of peaks - 1) / time from the first to the last peak. It does not depend on how long the person stood still inside the trimmed signal.
 
For a still recording the program prints `Steps: 0` and `-` for the cadence, because there is no walking.
 
### Evaluate all recordings (`evaluate.py`)
 
```
python evaluate.py              # every recording in data/manifest.csv
python evaluate.py --worst 3    # failure figures for the 3 worst recordings (default: 5)
python evaluate.py --sweep      # also run the parameter sweep and draw the filter response
```
 
It runs `analyze()` from `stepcounter.py` on every row of the manifest, compares the result with the real count and saves everything in `results/`:
 
| Output | Content |
|---|---|
| `per_recording.csv` | One row per recording: real and estimated steps, step error (%), both cadences, cadence error, mismatch flag, error message if the file failed |
| `summary.csv` | Position x activity table. Moving activities: mean absolute step error (%). Still: mean number of false steps. |
| `error_plot.png` | Signed step error of every moving recording, colored by position, with the ±5 % target band |
| `worst/<name>.png` | For each of the worst recordings: filtered signal with peaks next to the spectrum |
| `parameter_sweep.csv` | Only with `--sweep`: mean absolute step error (%) for each cut-off x prominence pair (Experiment 3) |
| `filter_response.png` | Only with `--sweep`: frequency response of the Butterworth filter (Experiment 3) |
 
The console shows the per-recording table, the summary table, the list of worst recordings, and pass/fail lines for the team targets:
- hand and pocket walking: mean step error below 5 %,
- hand and pocket walking: mean cadence error within ±5 steps/min,
- still recordings: fewer than 5 false steps.
 
Notes:
- `evaluate.py` reads all six manifest columns. Rows with an empty `true_steps` are skipped, and a recording that fails to load is listed with its error and does not stop the others.
- The "cadence error" compares the spectrum cadence with a reference cadence computed from the real step count: `cad_peaks x true_steps / estimated_steps`. The walking time was not measured with a stopwatch, so it is taken from the detected peaks. This reference is only as good as the peak detection.
- `mismatch` is set when the spectrum cadence and the peaks cadence differ by more than `CADENCE_MISMATCH`. Such a recording is worth a look.
 
### Parameter sweep (`python evaluate.py --sweep`)
 
The sweep tries each cut-off frequency (2.5, 3, 4, 5 Hz) with each prominence factor (0.3, 0.5, 0.8) on all moving recordings and calculates the mean absolute step error (%) for every pair. The result is saved in `results/parameter_sweep.csv` (rows: cut-off, columns: prominence factor) and printed. `--sweep` also saves the filter frequency response to `results/filter_response.png`. These are the table and figure for Experiment 3. The functions are `parameter_sweep()` and `plot_filter_response()` in `steps.py`.
 
`plot_peaks(s, y, peaks, ...)` in `steps.py` draws the preprocessed and filtered signal with the detected peaks. `python stepcounter.py <file> --plot` also saves a peaks figure.
 
### How keywords work
 
The file name is split at `_` and each keyword must match one whole part. So in `ceng1_pocket_walk_01.csv`, the keywords `ceng1`, `pocket`, `walk` and `01` all match. The same rule applies to the scripts below and to `stepcounter.py`.
 
## Recording data
 
phyphox settings:
- Experiment: **Acceleration with g** (gravity included).
- Export: **CSV (Comma, decimal point)**.
- Use "Timed run" with a delay (for example 10 s). Turn off battery saver.
 
For every recording: stand still 5 s, do the activity, stand still 5 s. The first and last 5 s are cut automatically.
 
File name: `member_position_activity_repeat.csv`
 
| Part | Values |
|---|---|
| member | `ee1`, `ee2`, `ceng1`, `ceng2`, `ceng3` |
| position | `hand`, `pocket`, `bag` |
| activity | `walk`, `run`, `stairs`, `still` |
| repeat | `01`, `02`, ... |
 
Example: `ceng1_pocket_walk_01.csv`. Put all recordings in `data/raw/`, without sub-folders. If a recording is wrong, record a new one (`_02`) instead of editing the old one.
 
For stairs, count every step, including steps on the landings, because the program counts every step wave.
 
### The manifest
 
`data/manifest.csv` lists every recording with its real, hand-counted step count (use `0` for still recordings):
 
```
file,member,phone,position,activity,true_steps
ceng1_pocket_walk_01.csv,CENG-1,Xiaomi Redmi Note 13 Pro,pocket,walk,100
ceng1_pocket_still_01.csv,CENG-1,Xiaomi Redmi Note 13 Pro,pocket,still,0
```
 
Save it as a comma-separated CSV (not with `;`). `stepcounter.py` reads only `file` and `true_steps`. `evaluate.py` uses all six columns, so fill every column.
 
## Loader: which CSV files it can read
 
`loader.py` is written to read the exports of different phones. It handles:
- comma or semicolon as the separator (it checks the first line),
- decimal comma (for example `9,78`) in semicolon files,
- different column names (it looks for the words `time` and `acceleration x/y/z` in the header, in any letter case),
- broken rows (values that are not numbers are removed),
- duplicate time stamps (removed) and unsorted time (sorted),
- a byte order mark at the start of the file.
 
If a column is missing, it stops with a message that lists the columns that exist. `resample` then puts each axis on an equal 100 Hz time grid with linear interpolation.
 
## Other scripts
 
The first four accept a file path, `all` or keywords. `synthetic.py` takes no argument.
 
| Command | What it does |
|---|---|
| `python loader.py walk` | Loads each file and prints samples, duration, average sampling rate and a resampling check. A bad file prints its error and the others continue. |
| `python preprocess.py walk` | Prints the number of samples after trimming, the mean (about 0) and min/max. |
| `python cadence.py walk` | Prints the step frequency and cadence from the spectrum. Stops at the first file that fails. |
| `python plot_signals.py walk` | Saves a figure with the raw axes, the magnitude and the gravity-removed signal to `results/<name>_signals.png`. Also prints the average sampling rate and the largest gap between samples. |
| `python synthetic.py` | Creates a fake recording (1.8 Hz walking, 90 true steps) in `data/synthetic/`. Test it with `python stepcounter.py data/synthetic/synthetic_test.csv --true 90`. |
 
Keywords search only `data/raw/`, so the synthetic file must be given by its path.
 
## Experiment 2: spectrum and cadence (`experiment2.py`)
 
**Purpose:** to find the step frequency from the spectrum and to see where this method works and where it fails. The program takes the largest peak of the Hann-windowed spectrum of the gravity-removed magnitude between 0.5 and 4 Hz as the step frequency and compares the resulting cadence with the reference cadence (see `evaluate.py`). It then tests the harmonic rule and the effect of a short recording, and looks at the two recordings where the spectrum and the peaks disagree.
 
```
python experiment2.py
```
 
It needs `data/raw/` and `data/manifest.csv`. It reads the EE-1 recordings (hand, pocket, bag, run, stairs) and the two CENG-1 mismatch recordings by name, and every moving recording in the manifest for the cadence table. Everything is saved in `results/`:
 
| Output | Content |
|---|---|
| `exp2_spectra.png` | Spectra of the EE-1 recordings: hand walk, pocket walk, bag walk, pocket run (power divided by the largest peak; dashed line: step frequency) |
| `exp2_harmonic_rule.png` | Half-frequency problem in `ee1_pocket_stairs_01`: z axis alone before and after the harmonic rule, next to the magnitude |
| `exp2_short_recording.png` | Spectrum of one walk (`ee1_hand_walk_01`) cut to 5, 10 and 20 s windows |
| `exp2_short_recording.csv` | Effect of the recording length: number of windows, frequency resolution, range of the estimated cadence |
| `exp2_mismatch.png` | Pace over time (10 steps) and spectrum of `ceng1_pocket_run_01` and `ceng1_pocket_stairs_01` |
| `exp2_cadence.csv` | Largest spectral peak, spectrum cadence, reference cadence and cadence error of every moving recording |
 
The console also shows the harmonic rule result, the table for the recording length, statistics of the two mismatch recordings, the mean absolute cadence error for each activity and position, and how many recordings have their largest peak below `HARM_MAX_F`.
 
Main findings:
- Each spectrum has one narrow peak at the step frequency. Smaller peaks near twice that frequency are harmonics.
- For walking in the hand and in the pocket the spectrum cadence is within about 3 steps/min of the reference. Running and stairs give larger errors.
- The harmonic rule was not needed for the magnitude in any of the moving recordings. It is needed when a single axis is used, because then the largest peak can be at the stride frequency (half of the step frequency).
- A shorter recording gives a wider peak and more scattered estimates. About 60 s gives a resolution of 1 step/min, 10 s only 6 steps/min.
 
## Files
 
```
step_counter/
├── loader.py         # read phyphox CSV, resample to an equal time grid
├── preprocess.py     # magnitude, trim, remove gravity
├── cadence.py        # spectrum and cadence, harmonic rule
├── steps.py          # low-pass filter, peak detection, parameter sweep, filter figure
├── stepcounter.py    # command-line program
├── evaluate.py       # evaluation of all recordings (tables and figures)
├── recordings.py     # turns file paths / keywords into a list of files, reads the manifest
├── plot_signals.py   # time-domain figures and sampling summary
├── synthetic.py      # fake recording with a known step count
├── config.py         # all parameters
├── data/raw/         # phyphox CSV recordings
├── data/manifest.csv # real step counts
├── results/          # generated tables and figures (not in Git)
├── requirements.txt
└── README.md
```
 
Function names and inputs/outputs of `load_phyphox`, `resample`, `magnitude`, `preprocess`, `estimate_cadence`, `count_steps` and `analyze` are fixed, so modules can be changed without breaking each other.
 
## Parameters
 
All parameters are in `config.py`.
 
| Parameter | Value | Meaning |
|---|---|---|
| `FS` | 100 Hz | Equal time grid after resampling |
| `TRIM_S` | 5 s | Cut from the start and the end |
| `CADENCE_BAND` | 0.5-4 Hz | Search band for the step frequency |
| `NFFT` | 65536 | The spectrum is a Hann-windowed FFT of the whole trimmed recording, zero-padded to this many points |
| `HARM_MAX_F`, `HARM_RATIO`, `HARM_SEARCH` | 1.3 Hz, 0.5, 0.2 Hz | Harmonic rule: if the peak is below 1.3 Hz and the power at 2x is more than 50 % of it, the step frequency is 2x the peak |
| `FILTER_ORDER` | 4 | Butterworth low-pass, applied with `filtfilt` (zero phase) |
| `CUTOFF_MIN`, `CUTOFF_MAX`, `CUTOFF_FACTOR` | 3, 5, 1.6 | Cut-off = max(3, min(5, 1.6 x f_step)) Hz |
| `MIN_DIST_FLOOR`, `MIN_DIST_FACTOR` | 0.25 s, 0.6 | Minimum time between peaks = max(0.25, 0.6 / f_step) s |
| `PROM_FACTOR` | 0.5 | Minimum prominence = 0.5 x std of the filtered signal |
| `STILL_STD` | 0.3 m/s² | Below this standard deviation the phone is still, so 0 steps |
| `MIN_DURATION_S` | 10 s | Shorter recordings are rejected |
| `MANIFEST`, `MANIFEST_*_COL` | | Manifest path and column names |
| `ACTIVITIES`, `POSITIONS` | walk, run, stairs, still / hand, pocket, bag | Row and column order of the summary table |
| `RESULTS_DIR`, `WORST_K`, `CADENCE_MISMATCH` | `results`, 5, 5 steps/min | Output folder, default number of worst recordings, cadence mismatch limit |
 
## Notes and limitations
 
- The cadence from the spectrum is not meaningful for still recordings, so the program prints `-`.
- Parameters are tuned on the team's own recordings, so the results can be slightly optimistic. A recording that was never used for tuning should be tested separately.
- Expected hard cases: pocket (half frequency, fixed by the harmonic rule), bag (weak and unclear peaks), running (the cut-off can remove steps), stairs with landings (rhythm changes), still (small vibrations).
- Generated files (`results/`, `data/synthetic/`, `__pycache__/`, `.vscode/`) are ignored by Git.
 
## References
 
 A. V. Oppenheim, A. S. Willsky and S. H. Nawab, Signals and Systems, 2nd ed. Prentice Hall, 1996