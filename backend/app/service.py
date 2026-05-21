from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from .db import next_sequence
from .ledger import calculate_balances, format_cents, parse_amount_to_cents, settle_balances


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def create_group(db, name: str, member_names: list[str]) -> dict:
    clean_name = name.strip()
    clean_members = [member.strip() for member in member_names if member.strip()]

    if not clean_name:
        raise AppError("group name is required")
    if not clean_members:
        raise AppError("at least one member is required")
    if len(set(clean_members)) != len(clean_members):
        raise AppError("member names must be unique within a group")

    group_id = next_sequence(db, "groups")
    members = [{"id": next_sequence(db, "members"), "name": member} for member in clean_members]

    try:
        db.groups.insert_one({"_id": group_id, "name": clean_name, "members": members})
    except DuplicateKeyError as exc:
        raise AppError("could not create group") from exc

    return get_group(db, group_id)


def get_group(db, group_id: int) -> dict:
    group = db.groups.find_one({"_id": group_id})
    if not group:
        raise AppError("group not found", status_code=404)

    expenses = db.expenses.find({"group_id": group_id}).sort("_id", 1)

    return {
        "id": group["_id"],
        "name": group["name"],
        "members": sorted(group["members"], key=lambda member: member["id"]),
        "expenses": [_serialize_expense(expense) for expense in expenses],
    }


def add_expense(
    db,
    group_id: int,
    description: str,
    amount: str,
    payers: list[dict],
    participant_ids: list[int],
) -> dict:
    group = db.groups.find_one({"_id": group_id})
    if not group:
        raise AppError("group not found", status_code=404)

    clean_description = description.strip()
    if not clean_description:
        raise AppError("description is required")

    amount_cents = parse_amount_to_cents(amount)
    if not payers:
        raise AppError("at least one payer is required")
    if not participant_ids:
        raise AppError("at least one participant is required")

    member_ids = {member["id"] for member in group["members"]}
    payer_ids = [payer["member_id"] for payer in payers]
    if len(set(payer_ids)) != len(payer_ids):
        raise AppError("payer member ids must be unique")
    if len(set(participant_ids)) != len(participant_ids):
        raise AppError("participant ids must be unique")
    if not set(payer_ids).issubset(member_ids):
        raise AppError("all payers must belong to the group")
    if not set(participant_ids).issubset(member_ids):
        raise AppError("all participants must belong to the group")

    payer_rows = []
    for payer in payers:
        payer_amount_cents = parse_amount_to_cents(payer["amount"])
        payer_rows.append({"member_id": payer["member_id"], "amount_cents": payer_amount_cents})

    if sum(payer["amount_cents"] for payer in payer_rows) != amount_cents:
        raise AppError("payer amounts must add up to the expense amount")

    expense_id = next_sequence(db, "expenses")
    expense = {
        "_id": expense_id,
        "group_id": group_id,
        "description": clean_description,
        "amount_cents": amount_cents,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "payers": sorted(payer_rows, key=lambda payer: payer["member_id"]),
        "participant_ids": sorted(participant_ids),
    }

    try:
        db.expenses.insert_one(expense)
    except DuplicateKeyError as exc:
        raise AppError("could not add expense") from exc

    return _serialize_expense(expense)


def get_balances(db, group_id: int) -> list[dict]:
    group = get_group(db, group_id)
    balances = calculate_balances(db, group_id)
    return [
        {
            "member_id": member["id"],
            "member_name": member["name"],
            "amount": format_cents(balances[member["id"]]),
        }
        for member in group["members"]
    ]


def get_settlements(db, group_id: int) -> list[dict]:
    group = get_group(db, group_id)
    member_names = {member["id"]: member["name"] for member in group["members"]}
    raw_settlements = settle_balances(calculate_balances(db, group_id))

    return [
        {
            "from_member_id": settlement["from_member_id"],
            "from_member_name": member_names[settlement["from_member_id"]],
            "to_member_id": settlement["to_member_id"],
            "to_member_name": member_names[settlement["to_member_id"]],
            "amount": format_cents(settlement["amount_cents"]),
        }
        for settlement in raw_settlements
    ]


def _serialize_expense(expense: dict) -> dict:
    return {
        "id": expense["_id"],
        "description": expense["description"],
        "amount": format_cents(expense["amount_cents"]),
        "created_at": expense["created_at"],
        "payers": [
            {"member_id": payer["member_id"], "amount": format_cents(payer["amount_cents"])}
            for payer in expense["payers"]
        ],
        "participant_ids": expense["participant_ids"],
    }
