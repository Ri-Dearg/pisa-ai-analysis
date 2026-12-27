"""Extract Irish students from the PISA 2022 and 2025 student questionnaire files.

Reads the OECD student files in ``data/``, keeps Irish students (``CNT == 'IRL'``)
and only the variables the analysis uses, harmonises codes across the two cycles,
and writes one tidy file: ``data/pisa_irl_2022_2025.csv``.

The raw OECD files (2-4 GB each) and the extract both stay out of version control.
The OECD's terms do not allow student-level data to be passed on, so the paper points
to this script and the OECD download page instead of sharing the extract.

Run from the repository root::

    python extract.py

Attributes:
    DATA_DIR: Folder holding the raw OECD files and the extract.
    OUT_CSV: Path of the harmonised extract.
    COUNTRY: PISA country code to keep.
    SOURCES: Raw file and pyreadstat reader for each cycle.
    ITEMS: The six online-information items asked in both cycles.
    REPLICATES: The 80 BRR-Fay replicate weights.
    RECODES: Per-cycle source variable and code map for variables whose coding
        differs between cycles (gender; test mode, whose codes flipped).
    VALID: Valid value range per variable; anything outside becomes missing.

"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
import pyreadstat

DATA_DIR = Path(__file__).resolve().parent / 'data'
OUT_CSV = DATA_DIR / 'pisa_irl_2022_2025.csv'
COUNTRY = 'IRL'

Reader = Callable[..., tuple[pd.DataFrame, Any]]
SOURCES: dict[int, tuple[Path, Reader]] = {
    2022: (DATA_DIR / 'CY08MSP_STU_QQQ.SAS7BDAT', pyreadstat.read_sas7bdat),
    2025: (DATA_DIR / 'CY09_MS_STU_PUF.sav', pyreadstat.read_sav),
}

ITEMS = [f'IC180Q0{i}JA' for i in range(2, 8)]
REPLICATES = [f'W_FSTURWT{i}' for i in range(1, 81)]
COMMON = [
    'CNT',
    'CNTSCHID',
    'CNTSTUID',
    'STRATUM',
    'Option_ICTQ',
    'ISCEDP',
    'AGE',
    'ESCS',
    'IMMIG',
    'ICTINFO',
    *ITEMS,
    'W_FSTUWT',
    *REPLICATES,
]

# 2022 ST004D01T: 1 Female, 2 Male. 2025 MALE: 0 Female / Other, 1 Male.
# 2022 ADMINMODE: 1 Paper, 2 Computer. 2025 ADMINMODE: 1 Computer, 2 Paper.
RECODES: dict[str, dict[int, tuple[str, dict[int, int]]]] = {
    'male': {2022: ('ST004D01T', {1: 0, 2: 1}), 2025: ('MALE', {0: 0, 1: 1})},
    'computer_based': {
        2022: ('ADMINMODE', {1: 0, 2: 1}),
        2025: ('ADMINMODE', {1: 1, 2: 0}),
    },
}

# PISA stores non-responses as codes (5-9, 95-99, 9995-9999). In the 2025 SPSS file
# they are plain values, not declared as missing, so anything outside the valid
# range is set to missing explicitly.
VALID = {
    **dict.fromkeys(ITEMS, (1, 4)),
    'IMMIG': (1, 3),
    'ISCEDP': (100, 899),
    'AGE': (14, 18),
    'ESCS': (-10, 10),
    'ICTINFO': (-10, 10),
}


def country_block(path: Path, reader: Reader, country: str) -> tuple[int, int]:
    """Locate the contiguous rows belonging to one country.

    The OECD files are sorted by country, so reading only ``CNT`` once and then
    the full column set for that block is far faster than a full read.

    Args:
        path: Raw OECD file.
        reader: pyreadstat reader for the file's format.
        country: Three-letter PISA country code.

    Returns:
        The row offset of the country's first student and the number of rows.

    Raises:
        ValueError: If the country is missing or its rows are not contiguous.

    """
    cnt, _ = reader(path, usecols=['CNT'])
    idx = cnt.index[cnt['CNT'] == country]
    if idx.empty:
        msg = f'{country} not found in {path.name}'
        raise ValueError(msg)
    first, last = int(idx[0]), int(idx[-1])
    if last - first + 1 != len(idx):
        msg = f'{country} rows are not contiguous in {path.name}'
        raise ValueError(msg)
    return first, len(idx)


def read_cycle(cycle: int) -> pd.DataFrame:
    """Read and harmonise one cycle's Irish students.

    Args:
        cycle: PISA cycle year, 2022 or 2025.

    Returns:
        One row per Irish student, with a ``cycle`` column, harmonised ``male``
        (1 = male, 0 = female, or "female / other" in 2025) and ``computer_based``
        flags, and out-of-range codes set to missing.

    """
    path, reader = SOURCES[cycle]
    sources = {source for source, _ in (spec[cycle] for spec in RECODES.values())}
    offset, n_rows = country_block(path, reader, COUNTRY)
    df, _ = reader(
        path,
        usecols=[*COMMON, *sorted(sources)],
        row_offset=offset,
        row_limit=n_rows,
    )

    for new_col, spec in RECODES.items():
        source, codes = spec[cycle]
        df[new_col] = df[source].map(codes)
    df = df.drop(columns=sorted(sources))

    for col, (low, high) in VALID.items():
        df[col] = df[col].where(df[col].between(low, high))

    df.insert(0, 'cycle', cycle)
    return df


def main() -> None:
    """Build the extract and print a short check of what was written."""
    frames = [read_cycle(cycle) for cycle in SOURCES]
    data = pd.concat(frames, ignore_index=True)
    data.to_csv(OUT_CSV, index=False)

    print(f'Wrote {OUT_CSV.name}: {len(data):,} rows x {data.shape[1]} columns')
    counted = [*ITEMS, 'male', 'computer_based', 'ESCS', 'IMMIG', 'ISCEDP']
    check = data.groupby('cycle')[counted].count()
    check.insert(0, 'students', data.groupby('cycle').size())
    print(check.T.to_string())


if __name__ == '__main__':
    main()
