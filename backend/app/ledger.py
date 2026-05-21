from decimal import Decimal, InvalidOperation


CENT = Decimal("0.01")


def parse_amount_to_cents(amount: str) -> int:
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("amount must be a decimal number")

    if value <= 0:
        raise ValueError("amount must be greater than zero")

    cents = value * 100
    if cents != cents.to_integral_value():
        raise ValueError("amount must have at most two decimal places")

    return int(cents)


def format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def calculate_balances(db, group_id: int) -> dict[int, int]:
    group = db.groups.find_one({"_id": group_id})
    members = group["members"] if group else []
    balances = {member["id"]: 0 for member in members}

    expenses = db.expenses.find({"group_id": group_id}).sort("_id", 1)

    for expense in expenses:
        payers = expense["payers"]
        participants = sorted(expense["participant_ids"])

        for payer in payers:
            balances[payer["member_id"]] += payer["amount_cents"]

        base_share = expense["amount_cents"] // len(participants)
        remainder = expense["amount_cents"] % len(participants)
        for index, member_id in enumerate(participants):
            share = base_share + (1 if index < remainder else 0)
            balances[member_id] -= share

    return balances


def settle_balances(balances: dict[int, int]) -> list[dict[str, int]]:
    debtors = [
        {"member_id": member_id, "amount_cents": -amount_cents}
        for member_id, amount_cents in sorted(balances.items())
        if amount_cents < 0
    ]
    creditors = [
        {"member_id": member_id, "amount_cents": amount_cents}
        for member_id, amount_cents in sorted(balances.items())
        if amount_cents > 0
    ]

    settlements: list[dict[str, int]] = []
    debtor_index = 0
    creditor_index = 0

    while debtor_index < len(debtors) and creditor_index < len(creditors):
        debtor = debtors[debtor_index]
        creditor = creditors[creditor_index]
        amount = min(debtor["amount_cents"], creditor["amount_cents"])

        settlements.append(
            {
                "from_member_id": debtor["member_id"],
                "to_member_id": creditor["member_id"],
                "amount_cents": amount,
            }
        )

        debtor["amount_cents"] -= amount
        creditor["amount_cents"] -= amount

        if debtor["amount_cents"] == 0:
            debtor_index += 1
        if creditor["amount_cents"] == 0:
            creditor_index += 1

    return settlements
