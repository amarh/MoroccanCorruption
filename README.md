# MoroccanCorruption

Research report on corruption in Morocco, covering archival evidence from the late pre-Protectorate and colonial periods, post-independence institutions, early surveys, households’ experiences of public services, and the political economy of public contracts, business entry, land, water and oversight. The report includes an executive summary, introduction, historical and thematic analysis, recommendations and a conclusion. The quantitative coverage extends through the 2025 Corruption Perceptions Index, with selected evidence published in 2026.

| Edition | Web | Word | PDF |
| --- | --- | --- | --- |
| Français | [Lire](https://amarh.github.io/MoroccanCorruption/) | [DOCX](docs/assets/report-fr.docx) | [PDF](docs/assets/report-fr.pdf) |
| العربية | [اقرأ](https://amarh.github.io/MoroccanCorruption/ar/) | [DOCX](docs/assets/report-ar.docx) | [PDF](docs/assets/report-ar.pdf) |
| English | [Read](https://amarh.github.io/MoroccanCorruption/en/) | [DOCX](docs/assets/report-en.docx) | [PDF](docs/assets/report-en.pdf) |

[Download the observations](docs/data/observations.csv). Each row includes the unit, denominator or meaning, comparability note and a source URL where available. Blank values flag gaps. The 1998 and 1999 CPI scores appear on the original 0–10 scale in the historical section. The comparable CPI time series starts in 2012. The 2007 Enterprise Survey observation is shown separately from the later surveys. The source data are in [evidence.json](report/evidence.json) and the references in [sources.json](report/sources.json).

To rebuild, run `node scripts/charts.cjs` with Playwright and Chrome available, then `python scripts/build.py` with python-docx and lxml. On Windows with Microsoft Word installed, `scripts/export-pdf.ps1` refreshes page fields and exports the PDFs. GitHub Pages serves the `docs` directory.
