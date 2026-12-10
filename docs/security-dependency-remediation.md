# Dependency remediation

Run 210 reported 126 advisory entries across six packages (including duplicates). Transport and API tests passed. Set minimum versions from the audit fix recommendations; FastAPI must resolve compatibly with patched Starlette. These constraints are provisional until installation, regression tests and audit succeed. No advisory suppression. NLTK advisories without fixed versions may remain; if so replace the newspaper parser dependency with a maintained alternative and retest. Do not deploy publicly until release gates pass.
