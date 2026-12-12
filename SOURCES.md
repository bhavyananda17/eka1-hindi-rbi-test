# Source documents

Four versions of the RBI master circular on DAY-NRLM (loans to rural women's self-help groups), in Hindi.
Run `extract_docs.py` to download them into `data/`. That folder is ignored by git: do not publish the text.

| File | Covers instructions up to |
|---|---|
| nrlm_2017-06.txt | 30 June 2017 |
| nrlm_2019-06.txt | 30 June 2019 |
| nrlm_2019-11.txt | 26 November 2019 |
| nrlm_2020-09.txt | 18 September 2020 |

Dates are stated in the opening paragraph of each document. The mid-2018 version is not included.

## Known problems

- The loan-size amounts in section 7.2.3 are missing from nrlm_2019-11 and nrlm_2020-09. The heading is there
  but the figures are not, probably lost when the page was scraped. Use the official RBI copy before asking about them.
- Some annexure tables are broken or incomplete in this copy.
- These are old rules and may have been replaced. Research use only, not banking advice.
- The dataset card says CC BY 4.0. RBI's own reuse terms still need to be confirmed.

Dataset: https://huggingface.co/datasets/damerajee/long_context_hindi

## Test questions

`questions.csv` (1-10) and `questions_final.csv` (11-30) each list the source line that holds the answer.
Questions 1-10 were used while building the search. 11-30 were written after the setup was frozen, see `results/frozen_setup.json`.
