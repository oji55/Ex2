# Finance Tracker API

A simple Flask REST API for tracking expenses, built as a demo project for CI/CD with GitHub Actions.

## Features

- Health check endpoint
- List, create, fetch, and delete expenses
- Input validation on expense creation
- Unit tests with pytest

## Run locally

```bash
python -m pip install -r requirements.txt
python app.py
```

The API runs at `http://localhost:5000`.

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | API info |
| GET | `/health` | Health check |
| GET | `/expenses` | List all expenses |
| POST | `/expenses` | Create an expense (`description`, `amount`) |
| GET | `/expenses/<id>` | Get one expense |
| DELETE | `/expenses/<id>` | Delete an expense |

Example:

```bash
curl -X POST http://localhost:5000/expenses \
  -H "Content-Type: application/json" \
  -d '{"description": "Lunch", "amount": 12.5}'
```

## Tests

```bash
python -m pytest -q
```

## CI/CD

This project uses GitHub Actions for continuous integration and delivery:

- **CI** (`.github/workflows/ci.yml`): runs on every push and pull request to `main`/`develop`. Checks syntax, runs the test suite on Python 3.10–3.12, and performs a smoke test.
- **CD** (`.github/workflows/cd.yml`): runs on pushes to `main` and on `v*` tags. Builds a release artifact, then deploys to staging or production.

See [docs/CICD.md](docs/CICD.md) for full workflow details and setup instructions.
