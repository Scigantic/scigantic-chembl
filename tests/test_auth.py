import duckdb
import pytest
from botocore.credentials import Credentials
from botocore.stub import Stubber

from scigantic_chembl import auth


@pytest.fixture(autouse=True)
def fresh_auth(monkeypatch):
    monkeypatch.setattr(auth, "_credentials", None)
    monkeypatch.setattr(auth, "_client", None)


def test_missing_credentials_error_says_what_to_do(monkeypatch):
    monkeypatch.setattr(auth.Session, "get_credentials", lambda self: None)
    with pytest.raises(auth.MissingCredentialsError, match="aws configure"):
        auth.secret_sql()
    with pytest.raises(auth.MissingCredentialsError, match="Requester Pays"):
        auth.s3_client()


def test_secret_is_accepted_by_duckdb_and_scoped_to_the_mirror(monkeypatch):
    # A quote in a credential must not break, or break out of, the statement.
    monkeypatch.setattr(auth, "_credentials", Credentials("AKIA'TEST", "se'cret", "to'ken"))
    con = duckdb.connect()
    con.execute(auth.secret_sql())
    [(scope, text)] = con.execute(
        "SELECT scope, secret_string FROM duckdb_secrets()"
    ).fetchall()
    assert scope == ["s3://scigantic-chembl"]
    assert "requester_pays=true" in text.lower()


def test_rotated_credentials_are_picked_up(monkeypatch):
    creds = Credentials("AKIAOLD", "s")
    monkeypatch.setattr(auth, "_credentials", creds)
    assert "AKIAOLD" in auth.secret_sql()
    creds.access_key = "AKIANEW"
    assert "AKIANEW" in auth.secret_sql()


def test_open_object_agrees_to_pay(monkeypatch):
    monkeypatch.setattr(auth, "_credentials", Credentials("AKIATEST", "s"))
    client = auth.s3_client()
    with Stubber(client) as stub:
        stub.add_response(
            "get_object",
            {"Body": "body"},
            {"Bucket": "scigantic-chembl", "Key": "k", "RequestPayer": "requester"},
        )
        assert auth.open_object("k") == "body"
