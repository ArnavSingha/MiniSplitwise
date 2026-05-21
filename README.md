# Mini Splitwise

A tiny Splitwise-style expense splitter with a FastAPI backend, MongoDB storage, and a minimal React frontend.

## Run with Docker

```bash
docker compose up --build
```

Then open:

- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

The backend seeds a `Road Trip` group with Alice, Bob, and Cara the first time MongoDB starts with an empty database.

## Run without Docker

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:MONGO_URI="mongodb://localhost:27017"
$env:MINI_SPLITWISE_DB_NAME="mini_splitwise"
uvicorn app.main:app --reload
```

Start MongoDB locally before running the backend, or use `docker compose up --build` to start MongoDB, the backend, and the frontend together.

Frontend:

```bash
cd frontend
npm install
npm run dev
```

On Windows PowerShell, if `npm` is blocked by the execution policy, use `npm.cmd install` and `npm.cmd run dev`.

## Tests

```bash
cd backend
pytest
```

## API shape

- `POST /groups`
- `GET /groups/{group_id}`
- `POST /groups/{group_id}/expenses`
- `GET /groups/{group_id}/balances`
- `GET /groups/{group_id}/settlements`

Amounts are accepted and returned as decimal strings such as `"12.50"`. The backend stores money as integer cents.
