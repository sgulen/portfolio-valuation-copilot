# Cold-Run Log

- **Run date:** 2026-12-10 ET
- **Environment:** Fresh local `.venv` created inside `portfolio-valuation-copilot`; Windows PowerShell; Python `3.14.7`; Streamlit `1.68.0`.
- **Requirements:** `streamlit>=1.36.0`, `pandas>=2.2.0`, `numpy>=1.26.0`, and `requests>=2.31.0` installed successfully; `pip check` reported `No broken requirements found.`

## Exact commands and observations

1. `python -m venv .venv` â€” exit `0`; elapsed `13.006 s`.
2. `\.venv\Scripts\python.exe -m pip install -r requirements.txt` â€” exit `0`; the initial fresh-environment install completed successfully. A measured confirmation run in the same fresh `.venv` reported all requirements already satisfied and elapsed `1.641 s`.
3. `\.venv\Scripts\python.exe -m unittest discover -s tests -v` â€” exit `0`; elapsed `5.972 s`; **8 tests ran, OK**.
4. `\.venv\Scripts\python.exe export_results.py` â€” exit `0`; elapsed `1.973 s`; wrote `docs/visible-output.json` and `docs/visible-output.md`.
5. `\.venv\Scripts\python.exe -m unittest discover -s tests -v` â€” exit `0`; elapsed `5.753 s`; **8 tests ran, OK**, including `test_evidence_graph_has_required_columns_and_no_empty_cells`.
6. `\.venv\Scripts\python.exe -m streamlit run app.py --server.headless true --server.port 8501` â€” launched briefly as process `32956`.
7. `Invoke-WebRequest http://127.0.0.1:8501/` â€” **HTTP `200`**; elapsed from smoke-test polling start to response `0.497 s`.
8. `Stop-Process -Id 32956 -Force` â€” Streamlit stopped; verified port `8501` was no longer listening.

- **Visible output location:** `docs/visible-output.md` and `docs/visible-output.json`.

