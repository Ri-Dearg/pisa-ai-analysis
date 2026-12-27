"""Extract the questions that ``comparison_questions.ipynb`` sets beside the main six.

Reads the OECD student files in ``data/``, keeps the 18 OECD countries that
``countries_comparison.ipynb`` compares, and writes
``data/pisa_comparison_2022_2025.csv.gz``. The file holds every agree/disagree question
that both cycles asked students, five questions on family talk about school, one on the
effort put into the questionnaire, and the weights.

The extract is student-level PISA data. The OECD's terms do not allow it to be
redistributed, so it is ignored by git: rebuild it from the raw files instead.

Run from the repository root (needs about 3 GB of free memory)::

    python extract_comparison.py

Attributes:
    OUT_CSV: Path of the extract.
    COUNTRIES: The 18 OECD countries compared in the paper.
    ICT: Agree/disagree questions in the ICT questionnaire, apart from the main six.
    MAIN_4: Four-point agree/disagree questions in the main student questionnaire.
    MAIN_5: Five-point agree/disagree questions in the main student questionnaire.
    FAMILY: How often the family talks about school, from never (1) to daily (5).
    EFFORT: Self-rated effort put into accurate answers, from 1 to 10.
    VALID_EXTRA: Valid ranges for the variables ``extract.py`` does not read.
    COLUMNS: Column order of the extract.

"""

import pandas as pd

from extract import DATA_DIR, ITEMS, RECODES, REPLICATES, SOURCES, VALID

OUT_CSV = DATA_DIR / 'pisa_comparison_2022_2025.csv.gz'
COUNTRIES = (
    *('AUS', 'AUT', 'BEL', 'CHE', 'DEU', 'ESP', 'EST', 'FIN', 'GRC'),
    *('HUN', 'IRL', 'ISL', 'ITA', 'JPN', 'KOR', 'POL', 'SVN', 'TUR'),
)
ICT = [
    *(f'IC172Q0{i}JA' for i in (1, 2, 3, 4, 7, 8)),
    *(f'IC179Q0{i}JA' for i in range(1, 7)),
    *(f'IC182Q0{i}JA' for i in range(1, 4)),
]
MAIN_4 = [
    *(f'ST034Q0{i}TA' for i in range(1, 7)),
    *(f'ST265Q0{i}JA' for i in range(1, 5)),
    *(f'ST324Q{i}JA' for i in (10, 11, 13)),
]
MAIN_5 = [
    *(f'ST307Q{i:02}JA' for i in (1, 2, 3, 7, 9, 10)),
    *(f'ST301Q{i:02}JA' for i in (1, 4, 6, 8, 10)),
]
FAMILY = [f'ST300Q{i:02}JA' for i in (1, 5, 8, 9, 10)]
EFFORT = 'ST331Q03JA'
VALID_EXTRA = {
    **dict.fromkeys([*ICT, *MAIN_4], (1, 4)),
    **dict.fromkeys([*MAIN_5, *FAMILY], (1, 5)),
    EFFORT: (1, 10),
}
WEIGHTS = ['W_FSTUWT', *REPLICATES]
BACKGROUND = ['ESCS', 'IMMIG', 'ISCEDP']
QUESTIONS = [*ITEMS, *ICT, *MAIN_4, *MAIN_5, *FAMILY, EFFORT]
COLUMNS = ['cycle', 'CNT', 'male', *BACKGROUND, *QUESTIONS, *WEIGHTS]


def read_cycle(cycle: int) -> pd.DataFrame:
    """Read one cycle, keep the 18 countries and set non-response codes to missing.

    Args:
        cycle: PISA cycle year, 2022 or 2025.

    Returns:
        One row per student with the columns in ``COLUMNS``. ``male`` is 1 for boys and
        0 for girls, or for "female / other" in 2025.

    """
    path, reader = SOURCES[cycle]
    source, codes = RECODES['male'][cycle]
    raw, _ = reader(path, usecols=['CNT', source, *BACKGROUND, *QUESTIONS, *WEIGHTS])
    data = raw[raw['CNT'].isin(COUNTRIES)].copy()
    data['male'] = data[source].map(codes)
    data['cycle'] = cycle
    for col, (low, high) in (VALID | VALID_EXTRA).items():
        if col in data:
            data[col] = data[col].where(data[col].between(low, high))
    data[WEIGHTS] = data[WEIGHTS].round(5)
    return data[COLUMNS]


def main() -> None:
    """Build the extract and print a short check of what was written."""
    data = pd.concat([read_cycle(cycle) for cycle in SOURCES], ignore_index=True)
    data = data.sort_values(['cycle', 'CNT'], kind='stable')
    data.to_csv(OUT_CSV, index=False)

    print(f'Wrote {OUT_CSV.name}: {len(data):,} rows x {data.shape[1]} columns')
    print('Countries:', data['CNT'].nunique())
    print('Missing weights:', int(data['W_FSTUWT'].isna().sum()))


if __name__ == '__main__':
    main()
