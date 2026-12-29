# CA2: checking and discussing online information (PISA 2022 and 2025)

Code for the Data Analytics CA2 paper (TU Dublin, MSc Human-Centred AI): *Are Irish 15-Year-Olds Checking Online Information Less? A Comparison of PISA 2022 and 2025 Across 18 OECD Countries*.

> **AI-generated:** this README was written with an AI tool, from the repository's code and outputs. The paper's statements describe how AI tools were used across the project, including the code.

**Research question:** Did Irish 15-year-olds' reported checking and discussing of online information fall between PISA 2022 and PISA 2025, and was the fall particular to Ireland?

## Setup

Python 3.13.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Data

The analysis uses two public student questionnaire files from the OECD. Download them into a folder called `data/`, under these names:

| Cycle | File | Size | From |
| --- | --- | --- | --- |
| PISA 2022 | `CY08MSP_STU_QQQ.SAS7BDAT` | 4.1 GB | <https://www.oecd.org/en/data/datasets/pisa-2022-database.html> |
| PISA 2025 | `CY09_MS_STU_PUF.sav` | 2.2 GB | <https://www.oecd.org/en/data/datasets/pisa-2025-database.html> |

The OECD's terms of use don't allow the student files to be passed on, so nothing at student level is in this repository. Git ignores the two files and the four extracts made from them. Everything in the notebooks and in `outputs/` is a result for a group of students.

Data source: Programme for International Student Assessment (PISA) Organisation for Economic Co-operation and Development (OECD), Paris.

### How the OECD's rules are followed

Numbers in square brackets are references, explained under [Sources](#sources).

- Estimates use the final student weight and all 80 replicate weights [17, pp. 188, 196–198].
- Non-response codes are set to missing, and answers are kept as the OECD published them.
- Countries count equally in averages [18, p. 20]. A country is compared only if more than half of its students answered all six questions in both cycles.
- The smallest group with its own estimate in the Irish notebook has 70 students, above the OECD's minimum of 30 students and 5 schools [18, p. 19].
- An asterisk marks countries that did not fully meet PISA's sampling standards in 2022 [16, pp. 15–19]. In Ireland, 77% of the eligible students took part in 2022, below the 80% standard [17, p. 333].
- Nothing identifies students or schools, and only group results are saved.

## Run order

Run the four scripts first, from this folder and in this order. They need about 3 GB of free memory.

| Script | Writes to `data/` | Holds |
| --- | --- | --- |
| `extract.py` | `pisa_irl_2022_2025.csv` | Irish students |
| `extract_countries.py` | `pisa_countries_2022_2025.csv.gz` | Every country that asked the six questions in both cycles |
| `extract_comparison.py` | `pisa_comparison_2022_2025.csv.gz` | The other agree/disagree questions, for 18 OECD countries |
| `extract_comparability.py` | `pisa_comparability_2022_2025.csv.gz` | Online schoolwork and the other extra questions. Needs `extract_countries.py` first |

Then run the notebooks in this order, because the last two check their figures against a table that `countries_comparison.ipynb` saves. Tables go to `outputs/tables/` and figures to `outputs/figures/`. Each takes a few minutes at most, and `comparability_checks.ipynb` also needs about 3 GB of free memory.

| Notebook | Question |
| --- | --- |
| `info_checking_analysis.ipynb` | Did the answers fall in Ireland, and did the questions keep their meaning? |
| `countries_comparison.ipynb` | Did they fall further than in 17 other OECD countries, and did the gaps between groups change? |
| `comparison_questions.ipynb` | Is it only these six questions, or did students answer everything lower? |
| `comparability_checks.ipynb` | Do the differences between the two surveys explain the fall, and what goes with Ireland's extra fall? |

`multigroup_factor_analysis.py` fits the multi-group factor analysis for the notebooks, because semopy can't hold parameters equal across groups.

## Where each result in the paper comes from

| In the paper | Notebook | Saved as |
| --- | --- | --- |
| Table 1 (other studies of the same questions) | None: read from the studies | |
| Table 2 (samples) | `info_checking_analysis`, `comparison_questions`, `comparability_checks` | `table1`, `table16`, `table19`, `table20` |
| Table 3 (comparability) | `info_checking_analysis`, `comparability_checks` | `table2`, `table6`, `table18` |
| Table 4 (change) | `info_checking_analysis`, `countries_comparison`, `comparability_checks` | `table3`, `table8`, `table9`, `table10`, `table21`, `table22` |
| Table 5 (groups) | `countries_comparison`, `comparability_checks` | `table11` and the notebook's robustness cell |
| Figure 1 (what is left of the fall) | `comparability_checks` | `fig8_allowances.pdf` |
| Figure 2 (comparison questions) | `comparison_questions` | `fig5_comparison_questions.pdf` |
| Figure 3 (countries) | `countries_comparison` | `fig3_countries.pdf` |
| Figure 4 (online schoolwork) | `comparability_checks` | `fig7_schoolwork.pdf` |
| Section 4.3, other digital use and remote teaching | `comparability_checks` | `table23`, `table24` |
| Section 4.3, talk at home | `comparison_questions` | `table16` |
| Section 4.3, online schoolwork and talk at home together | `comparability_checks` | `table25`, `table26` |

## Sources

The notebooks and this file cite sources as the paper does, in the ACM's numbered style. [1] to [23] are in the reference list of the paper, `paper/A00082654_Rory_Sheridan.pdf`. These six are used only in the notebooks:

- [24] Janine Buchholz and Johannes Hartig. 2019. Comparing attitudes across groups: An IRT-based item-fit statistic for the analysis of measurement invariance. *Applied Psychological Measurement* 43, 3 (2019), 241–250. https://doi.org/10.1177/0146621617748323
- [25] Michaela Cichrová, Adéla Hladká, and Patrícia Martinková. 2026. Refining effect size measures and classification for differential item functioning: Toward unified guidelines across methods. *British Journal of Mathematical and Statistical Psychology* (2026). Page numbers are for the open copy at https://arxiv.org/pdf/2606.21531. https://doi.org/10.1111/bmsp.70060
- [26] Rebecca DerSimonian and Nan Laird. 1986. Meta-analysis in clinical trials. *Controlled Clinical Trials* 7, 3 (1986), 177–188. https://doi.org/10.1016/0197-2456(86)90046-2
- [27] Anna A. Igolkina and Georgy Meshcheryakov. 2020. semopy: A Python package for structural equation modeling. *Structural Equation Modeling* 27, 6 (2020), 952–963. https://doi.org/10.1080/10705511.2019.1704289
- [28] Michael G. Jodoin and Mark J. Gierl. 2001. Evaluating Type I error and power rates using an effect size measure with the logistic regression procedure for DIF detection. *Applied Measurement in Education* 14, 4 (2001), 329–349. https://doi.org/10.1207/S15324818AME1404_2
- [29] Bruno D. Zumbo. 1999. *A Handbook on the Theory and Methods of Differential Item Functioning (DIF): Logistic Regression Modeling as a Unitary Framework for Binary and Likert-Type (Ordinal) Item Scores*. Directorate of Human Resources Research and Evaluation, Department of National Defense, Ottawa. Retrieved December 16, 2026 from http://faculty.educ.ubc.ca/zumbo/DIF/handbook.pdf

## Paper

The paper is in `paper/`, in the ACM conference template: `main.tex`, with its sections in `paper/sections/` and tables in `paper/tables/`. Build it with pdflatex, bibtex, then pdflatex twice.
