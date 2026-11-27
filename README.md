# Invoice Matching Service

Matches supplier invoices to purchase orders line by line. Clean invoices are approved automatically; price, quantity and unbilled-charge discrepancies are flagged for review before payment.

Built for accounts-payable workflows in the specialty trades (electrical, mechanical, plumbing), where suppliers bill against purchase orders and small errors add up.

## Try it

The homepage is an interactive line matcher: enter a PO line and an invoice line, and see whether it would be approved or flagged.

| Approved | Flagged |
|---|---|
| <img width="895" height="897" alt="approved" src="https://github.com/user-attachments/assets/fd8c08f8-8159-4324-b7ed-ffbdc72d05c5" />
| <img width="898" height="908" alt="flagged" src="https://github.com/user-attachments/assets/f75501a7-433a-4582-ad25-080862097cb3" />
|

## Quick start (Docker)

```
docker compose up --build
docker compose exec web python manage.py seed
docker compose exec web python manage.py createsuperuser
```

- `http://localhost:8000/` - interactive line matcher
- `http://localhost:8000/admin/` - invoices, POs and suppliers, filterable by status
- `http://localhost:8000/api/discrepancies/` - all discrepancies as JSON

## Run locally (no Docker)

```
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Without Postgres settings in the environment, the app falls back to SQLite.

## How matching works

Each invoice line is compared with the PO line it points to:

| Code | Rule |
|---|---|
| `PRICE` | Flagged if `abs(billed - po) > po x tolerance` (default 1%) |
| `QTY` | Billed quantity must match the PO exactly |
| `NOT_ON_PO` | Invoice line with no matching PO line (e.g. a surprise freight charge) |
| `NO_PO` | Invoice not linked to any purchase order |

`apply_statuses()` moves invoices from `pending` to `approved` or `flagged`.

## Design decisions

- **Price tolerance.** Suppliers often bill a cent or two off the PO price through rounding. Without a tolerance, reviewers spend time on differences that don't matter; 1% lets rounding through and still catches real overbilling. The check multiplies rather than divides, so a $0 PO line can never cause a division by zero. "More than 1%" means exactly 1% passes, and that boundary is tested.
- **One source of truth for the rules.** `check_line()` is a pure function used by both the batch matcher and the interactive page, so the rules live in one place and can be tested without a database.
- **No N+1 queries.** `select_related` and `prefetch_related` keep matching at 3 queries regardless of volume, enforced in tests with `assertNumQueries`.
- **Money as `Decimal`.** Floats drift; a one-cent drift in invoice matching means a false flag. Decimals are created from strings.
- **Idempotent status updates.** Only `pending` invoices are updated, so re-running matching is harmless and a manual approval is never overwritten. Updates run as bulk `UPDATE` statements inside a transaction.
- **`TextChoices` for statuses.** Values are defined once, so a typo fails loudly instead of saving bad data.
- **Deliberate `on_delete` rules.** Suppliers are `PROTECT`ed to keep the financial record, PO lines `CASCADE` with their PO, and invoices `SET_NULL` if their PO is removed, because a bill must never disappear.
- **Configuration from the environment.** Secret key, debug flag and database settings come from environment variables; PostgreSQL in Docker, SQLite locally.

## Tests

```
python manage.py test invoices
```

15 tests cover the matching rules, the tolerance boundary, status changes, protection of manual approvals, the interactive page and the query count.

## What I would build next

- **AI-assisted SKU matching** for invoice lines whose part numbers differ from the PO: embeddings plus keyword search, with low-confidence matches routed to a human.
- **Invoice document extraction:** parse supplier PDF invoices into structured lines with an LLM and schema validation, feeding them into this matcher.
- **Per-supplier tolerances and an approval API** with an audit log of who approved what.
