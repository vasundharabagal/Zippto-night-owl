# Zippto Night Owl: are late-night orders making or losing money?

**Answer: change nights, don't stop them.** End free night delivery, stop nights in Gurugram and Hyderabad, and keep Bengaluru and Mumbai on an 8-week trial.

- Live dashboard: https://zippto-night-owl-z2agxamgdpzq2fsfxnybq7.streamlit.app
- Report with CFO memo: [report.pdf](report.pdf)

## Files

| File | What it does |
| --- | --- |
| `decision_rule.md` | Keep, change or stop rule, committed before the order analysis |
| `01_clean.sql` | Cleans the raw data |
| `02_questions.sql` | The 12 questions |
| `run.py`, `answers.md` | Runs the questions and stores the answers |
| `03_analysis.py`, `results.md` | Unit economics, experiment and stress tests |
| `04_export.py`, `dashboard_data.parquet` | Builds the dashboard data |
| `app.py` | Streamlit dashboard |

## How to run

Unzip the competition dataset into a folder named `data_raw/`, then:

```
pip install -r requirements.txt
python run.py
python 03_analysis.py
python 04_export.py
streamlit run app.py
```

The raw data is not included in this repository.
