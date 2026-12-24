# SupplyChainIQ prototype data
Read `detail.md`. Only the material-supplier mapping is real; everything else is fictional.

    pip install pandas numpy openpyxl
    python scripts/generate_synthetic_data.py --seed 42
    python scripts/validate_data.py
