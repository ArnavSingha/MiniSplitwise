# Notes

## Ambiguity

The spec says an expense can have multiple payers and equal splits. I interpreted equal-only as applying to the people the expense is split among, not to payers. Payers therefore include explicit contribution amounts, and those amounts must add up to the expense total. That handles cases like one person paying the bill and another covering the tip.

## Data model

The backend uses `groups`, `members`, `expenses`, `expense_payers`, and `expense_participants`. `expenses` stores the total amount in cents. Payers and participants are join tables because both are many-to-many relationships between expenses and members.

I considered storing payer IDs and participant IDs as comma-separated values or JSON on `expenses`, but rejected it because validation, foreign keys, and later split extensions would be worse.

## Settlements

Balances are computed by adding payer contributions and subtracting each participant's equal share. If cents do not divide evenly, leftover cents go to participants by ascending member ID so the result is deterministic.

Settlements use a greedy debtor/creditor matching pass. It is compact and easy to reason about, and it usually produces a small number of transactions. It is not a proof of global optimality for every possible constructed case. An optimal version would search for the smallest transaction set, which is more complex and not worth it for this exercise.

## Production gaps

I used startup-time schema creation instead of migrations; in production I would use Alembic or Django migrations so schema changes are reviewable and reversible. I added basic indexes on group foreign keys, but I would also add pagination for `GET /groups/{id}` because it currently returns all expenses. I would tighten constraints further with more database-level checks, return structured validation codes, and add request logging plus error monitoring.

## Non-equal splits

I would replace `expense_participants` with an `expense_splits` table containing `expense_id`, `member_id`, `split_type`, and one of `amount_cents`, `percentage`, or `share_count`. Equal split could remain the default mode by generating equal `amount_cents` rows at write time or by storing `split_type = 'equal'` and deriving rows during calculation.

## AI tool usage

I used Codex to plan the app structure, scaffold the FastAPI and React code, and draft tests and documentation. I accepted the broad structure, but reviewed and adjusted the money handling, payer validation, and settlement logic because those are the parts most likely to hide subtle bugs.

## One thing I am not happy with

The UI is intentionally plain and functional, but the payer entry experience is still clunky. With more time I would make the common case smoother by defaulting the full amount to the selected payer and showing clearer inline validation before submit.
