from app.db import close_client, connect, initialize_database
from app.ledger import calculate_balances, format_cents, settle_balances
from app.service import add_expense, create_group
from fastapi.testclient import TestClient


def make_conn():
    db = connect("mongomock://localhost", "test_mini_splitwise")
    db.client.drop_database("test_mini_splitwise")
    initialize_database(db, seed=False)
    return db


def test_balance_calculation_equal_split():
    conn = make_conn()
    group = create_group(conn, "Trip", ["Alice", "Bob", "Cara"])
    alice, bob, cara = group["members"]

    add_expense(
        conn,
        group["id"],
        "Dinner",
        "30.00",
        [{"member_id": alice["id"], "amount": "30.00"}],
        [alice["id"], bob["id"], cara["id"]],
    )

    balances = calculate_balances(conn, group["id"])

    assert format_cents(balances[alice["id"]]) == "20.00"
    assert format_cents(balances[bob["id"]]) == "-10.00"
    assert format_cents(balances[cara["id"]]) == "-10.00"


def test_settlement_skips_zero_balance_member():
    alice_id = 1
    bob_id = 2
    cara_id = 3

    settlements = settle_balances({alice_id: 1000, bob_id: -1000, cara_id: 0})

    assert settlements == [
        {
            "from_member_id": bob_id,
            "to_member_id": alice_id,
            "amount_cents": 1000,
        }
    ]


def test_expense_payers_must_sum_to_total():
    conn = make_conn()
    group = create_group(conn, "Trip", ["Alice", "Bob"])
    alice, bob = group["members"]

    try:
        add_expense(
            conn,
            group["id"],
            "Snacks",
            "10.00",
            [{"member_id": alice["id"], "amount": "9.00"}],
            [alice["id"], bob["id"]],
        )
    except Exception as exc:
        assert "payer amounts must add up" in str(exc)
    else:
        raise AssertionError("expected validation failure")


def test_seeded_group_endpoint(monkeypatch):
    close_client()
    monkeypatch.setenv("MONGO_URI", "mongomock://localhost")
    monkeypatch.setenv("MINI_SPLITWISE_DB_NAME", "test_seeded_mini_splitwise")

    from app.main import app

    with TestClient(app) as client:
        response = client.get("/groups/1")

    assert response.status_code == 200
    assert response.json()["name"] == "Road Trip"
    close_client()
