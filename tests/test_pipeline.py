import sqlite3
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from clean_convocatorias import clean_career_name, parse_money
from nlp_taxonomy import classify_area


def test_parse_money():
    s = pd.Series(["1,935,662", "No_aplica", "0", ""])
    result = parse_money(s).tolist()
    assert result == [1935662, 0, 0, 0]


def test_clean_career_name():
    raw = "INGENIERIA CONTROL Y AUTOMATIZACIàN O AFINES,,"
    assert clean_career_name(raw) == "INGENIERIA CONTROL Y AUTOMATIZACION O AFINES"


def test_classify_area():
    assert classify_area("MEDICINA") == "Ciencias de la Salud"
    assert classify_area("INGENIERIA CIVIL") == "Ingeniería y Arquitectura"
    assert classify_area("DERECHO") == "Ciencias Sociales, Jurídicas y Humanas"


def test_sqlite_integrity():
    db_path = ROOT / "data" / "processed" / "convocatorias.db"
    assert db_path.exists(), "Falta convocatorias.db"
    conn = sqlite3.connect(db_path)
    try:
        n_dim = conn.execute("SELECT COUNT(*) FROM dim_carreras").fetchone()[0]
        n_fact = conn.execute("SELECT COUNT(*) FROM fact_convocatorias").fetchone()[0]
        assert n_dim == 32
        assert n_fact == 64
    finally:
        conn.close()
