# Turns command-line arguments into a list of recording files.
import csv
import glob
import os
import sys
import config


def recordings(args, raw_dir=config.RAW_DIR):
    """Turn command-line arguments into a list of recording CSV paths.

    args: the list of words typed after the script name (sys.argv[1:]).
      - One file path: only that file is used.
            python cadence.py data/raw/ceng1_pocket_walk_01.csv
      - 'all': every CSV in raw_dir.
            python cadence.py all
      - One or more keywords: every file whose name contains ALL of them.
        The name is split at '_' and each keyword must match one whole part,
        so member and repeat (ceng1, 01) work as keywords too.
            python cadence.py walk          (all walking files)
            python cadence.py pocket walk   (only pocket walking files)
            python cadence.py ceng1         (all files of ceng1)

    raw_dir: folder that is searched (default: config.RAW_DIR).

    Returns: sorted list of file paths.
    Exits with a message if nothing matches.
    """
    if len(args) == 1 and os.path.isfile(args[0]):
        return [args[0]]

    files = sorted(glob.glob(os.path.join(raw_dir, "*.csv")))
    if "all" in args:
        found = files
    else:
        keys = [a.lower() for a in args]
        found = []
        for path in files:
            words = os.path.splitext(os.path.basename(path))[0].lower().split("_")
            if all(k in words for k in keys):
                found.append(path)

    if not found:
        sys.exit("No recordings found for: " + " ".join(args))
    return found

def load_manifest(path=config.MANIFEST):
    """Read manifest.csv and return a dictionary that maps each recording's
    file name to its real step count.

    Example: {"ceng1_pocket_walk_01.csv": 100, "ceng1_pocket_still_01.csv": 0}

    Rows with an empty step count are skipped.
    Returns an empty dictionary if the manifest does not exist yet."""
    counts = {}
    if not os.path.exists(path):
        return counts
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            steps = row[config.MANIFEST_STEPS_COL].strip()
            if steps != "":
                counts[row[config.MANIFEST_FILE_COL]] = int(steps)
    return counts