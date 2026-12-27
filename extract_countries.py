"""Extract every country that asked the six online-information items in both cycles.

Reads the OECD student files in ``data/``, applies the same harmonisation as
``extract.py``, keeps the countries and economies with answers to all six items in
PISA 2022 and PISA 2025, and writes ``data/pisa_countries_2022_2025.csv.gz``.
``countries_comparison.ipynb`` works from that file only.

The extract is student-level PISA data. The OECD's terms do not allow it to be
redistributed, so it is ignored by git: rebuild it from the raw files instead.

Run from the repository root (needs about 3 GB of free memory)::

    python extract_countries.py

Attributes:
    OUT_CSV: Path of the harmonised extract.
    MIN_ANSWERS: Fewest valid answers per item and cycle for a country to be kept.
    READING: The ten plausible values in reading.
    BIRTH: Birth month and year, used only to work out the test month.
    AI_USE: AI-use variables, which exist in 2025 only.
    VALID_EXTRA: Valid ranges for the variables ``extract.py`` does not read.
    COLUMNS: Column order of the extract.

"""

import numpy as np
import pandas as pd

from extract import DATA_DIR, ITEMS, RECODES, REPLICATES, SOURCES, VALID

OUT_CSV = DATA_DIR / 'pisa_countries_2022_2025.csv.gz'
MIN_ANSWERS = 300
FIRST_AI_CYCLE = 2025

READING = [f'PV{i}READ' for i in range(1, 11)]
BIRTH = ['ST003D02T', 'ST003D03T']
AI_USE = ['IC171Q10DA', 'AIUSESCH']
VALID_EXTRA = {
    'ST003D02T': (1, 12),
    'ST003D03T': (2000, 2015),
    'IC171Q10DA': (1, 6),
    'AIUSESCH': (-10, 10),
    **dict.fromkeys(READING, (-500, 2000)),
}
COLUMNS = [
    'cycle',
    'CNT',
    'OECD',
    'CNTSCHID',
    'test_year',
    'test_month',
    'male',
    'ESCS',
    'IMMIG',
    'ISCEDP',
    *ITEMS,
    *AI_USE,
    *READING,
    'W_FSTUWT',
    *REPLICATES,
]


def raw_columns(cycle: int) -> list[str]:
    """Return the variables to read from one cycle's raw file."""
    recoded = {RECODES['male'][cycle][0]}
    ai_use = AI_USE if cycle >= FIRST_AI_CYCLE else []
    base = ['CNT', 'OECD', 'CNTSCHID', 'AGE', 'ESCS', 'IMMIG', 'ISCEDP']
    return [
        *base,
        *BIRTH,
        *sorted(recoded),
        *ITEMS,
        *ai_use,
        *READING,
        'W_FSTUWT',
        *REPLICATES,
    ]


def harmonise(df: pd.DataFrame, cycle: int) -> pd.DataFrame:
    """Set non-response codes to missing and give both cycles the same columns.

    PISA records age in completed months between birth and testing, so the test month
    is the birth month plus ``AGE`` in months.

    Args:
        df: Raw rows with the columns from ``raw_columns``.
        cycle: PISA cycle year, 2022 or 2025.

    Returns:
        One row per student with the columns in ``COLUMNS``.

    """
    df = df.copy()
    source, codes = RECODES['male'][cycle]
    df['male'] = df[source].map(codes)
    for col, (low, high) in (VALID | VALID_EXTRA).items():
        if col in df:
            df[col] = df[col].where(df[col].between(low, high))
    months = 12 * df['ST003D03T'] + df['ST003D02T'] - 1 + (12 * df['AGE']).round()
    df['test_year'], df['test_month'] = months // 12, months % 12 + 1
    df['cycle'] = cycle
    weights = ['W_FSTUWT', *REPLICATES]
    df[weights] = df[weights].round(5)
    return df.reindex(columns=COLUMNS)


def asked_everything(df: pd.DataFrame) -> set[str]:
    """Return the countries with at least ``MIN_ANSWERS`` valid answers to every item."""
    answers = df.groupby('CNT')[ITEMS].count().min(axis=1)
    return set(answers.index[answers >= MIN_ANSWERS])


def main() -> None:
    """Build the extract and print a short check of what was written."""
    frames = []
    for cycle, (path, reader) in SOURCES.items():
        raw, _ = reader(path, usecols=raw_columns(cycle))
        frames.append(harmonise(raw[raw['CNT'] != ''], cycle))
    keep = sorted(set.intersection(*(asked_everything(f) for f in frames)))
    data = pd.concat([f[f['CNT'].isin(keep)] for f in frames], ignore_index=True)
    data = data.sort_values(['cycle', 'CNT'], kind='stable')
    data.to_csv(OUT_CSV, index=False)

    print(f'Wrote {OUT_CSV.name}: {len(data):,} rows x {data.shape[1]} columns')
    print(f'{len(keep)} countries and economies: {" ".join(keep)}')
    complete = data[ITEMS].notna().all(axis=1).groupby(data['cycle']).sum()
    print('Complete on all six items:', complete.to_dict())
    print('Missing weights:', int(np.isnan(data['W_FSTUWT']).sum()))


if __name__ == '__main__':
    main()
