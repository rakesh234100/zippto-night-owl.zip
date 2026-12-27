# Zippto Night Owl
- Report: `docs/report.pdf` | CFO memo: `docs/cfo_memo.pdf`
- SQL: `sql/` (DuckDB) | answers with queries: `outputs/answers.md`
- Dashboard: `app.py` (live link: ADD AFTER DEPLOYING)

## Reproduce
Put the dataset CSVs and cost_sheet.json in `data/raw/`, then:

    pip install -r requirements.txt -r requirements-analysis.txt
    python run.py && python analysis.py > outputs/analysis_log.txt && python verify.py && python make_docs.py
    streamlit run app.py

Costs from the cost sheet are written into `sql/01_clean.sql` (22%, Rs 7, Rs 2,300).
