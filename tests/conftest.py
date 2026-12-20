import pandas as pd
import pytest
from src.db import build_db
from src.engine import Engine


@pytest.fixture(scope="session")
def engine(tmp_path_factory):
    db = str(tmp_path_factory.mktemp("db") / "claims.db")
    build_db("data/insurance_claims.csv", db)
    return Engine(db_path=db)


@pytest.fixture(scope="session")
def raw():
    """Independent pandas view of the data used to verify the SQL answers."""
    df = pd.read_csv("data/insurance_claims.csv")
    df["fraud"] = (df.fraud_reported == "Y").astype(int)
    return df
