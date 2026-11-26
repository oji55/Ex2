# CI/CD Workflow Documentation

This project uses **GitHub Actions** for continuous integration and continuous delivery. Two workflow files live in `.github/workflows/`.

---

## 1. CI Workflow — `.github/workflows/ci.yml`

**Purpose:** Verify every code change before it is merged.

### Triggers

| Event | Branches |
| --- | --- |
| `push` | `main`, `develop` |
| `pull_request` | `main`, `develop` |

### Jobs

**`test`** — runs on `ubuntu-latest`, in a matrix across Python `3.10`, `3.11`, and `3.12` (`fail-fast: false`, so all versions report independently).

| Step | What it does |
| --- | --- |
| Checkout | `actions/checkout@v4` clones the repository |
| Set up Python | `actions/setup-python@v5` installs the matrix Python version and caches pip downloads using `requirements.txt` as the cache key |
| Install dependencies | Upgrades pip and installs `requirements.txt` |
| Verify syntax | `python -m compileall -q app.py test_app.py` catches syntax errors |
| Run tests | `python -m pytest -q --tb=short` runs the 8 unit tests |
| Smoke test | Imports the app and asserts `/health` and `/` respond correctly |

### Success criteria

The workflow passes only if **all three** Python versions complete every step successfully. A failed step marks the check as failed and blocks merging if branch protection is enabled.

---

## 2. CD Workflow — `.github/workflows/cd.yml`

**Purpose:** Build a release artifact and deploy it to the right environment.

### Triggers

| Event | Condition | Result |
| --- | --- | --- |
| `push` to `main` | Every merge to main | Deploy to **staging** |
| `push` of `v*` tag (e.g. `v1.0.0`) | Version release | Deploy to **production** |
| `workflow_dispatch` | Manual | Build only (no deploy, since neither condition matches) |

`concurrency` is set to `deploy-${{ github.ref }}` with `cancel-in-progress: false`, so two deploys for the same ref never run at the same time and an in-progress deploy is never interrupted halfway.

### Jobs

#### `build` (always runs first)

1. Checkout and set up Python 3.12 with pip caching.
2. Install dependencies.
3. **Run tests as a deployment gate** — a failing test means no artifact is built and no deploy happens.
4. Create `finance-tracker.zip` containing `app.py`, `requirements.txt`, and a `vendor/` directory with all installed packages.
5. Upload the zip as a GitHub Actions artifact with 14-day retention.

#### `deploy-staging`

- Runs only when the trigger is a push to `main`.
- Uses the `staging` GitHub Environment (optional required reviewers, and a URL shown in the deployment UI).
- Downloads the artifact, copies it to the server with `appleboy/scp-action`, then uses `appleboy/ssh-action` to unzip, install requirements, restart the `finance-tracker` systemd service, and verify `/health`.

#### `deploy-production`

- Runs only when the trigger is a `v*` tag.
- Uses the `production` GitHub Environment (recommended: enable **required reviewers** for an approval gate).
- Same deployment steps as staging, against the production host.

> Both deploy jobs depend on `build` via `needs: build`, so a successful build and passing tests are guaranteed before any deployment.

---

## 3. Setup Instructions

### 3.1 Repository

1. Create a GitHub repository and push this project to it.
2. Confirm Actions are enabled under **Settings → Actions → General**.

### 3.2 Required secrets

Add these under **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Used by | Description |
| --- | --- | --- |
| `STAGING_HOST` | staging deploy | Hostname or IP of the staging server |
| `STAGING_USER` | staging deploy | SSH username |
| `STAGING_SSH_KEY` | staging deploy | Private SSH key for authentication |
| `PRODUCTION_HOST` | production deploy | Hostname or IP of the production server |
| `PRODUCTION_USER` | production deploy | SSH username |
| `PRODUCTION_SSH_KEY` | production deploy | Private SSH key for authentication |

### 3.3 Required variables (optional but recommended)

Add under **Settings → Secrets and variables → Actions → Variables**:

| Variable | Description |
| --- | --- |
| `STAGING_URL` | Public URL of the staging app, displayed in the staging environment |
| `PRODUCTION_URL` | Public URL of the production app, displayed in the production environment |

### 3.4 Environments

1. Go to **Settings → Environments** and create `staging` and `production`.
2. For `production`, add **required reviewers** so a tag push waits for manual approval.
3. Add the matching `*_URL` variables to each environment.

### 3.5 Server prerequisites

Each target server needs:

- SSH access for the configured user.
- `unzip`, `pip`, and `python` available.
- A systemd service named `finance-tracker` that runs the app (e.g. via `gunicorn`), with the working directory `/opt/finance-tracker`.
- The app reachable on port `5000` locally for the `/health` check.

---

## 4. Typical flow

```
Developer pushes branch / opens PR
        │
        ▼
   CI runs (3 Python versions)
        │  all green
        ▼
   Merge to main
        │
        ▼
   CD build (tests gate) ──► Deploy to staging
        │
        ▼  (after validation, tag v1.x.x)
   CD build (tests gate) ──► Approval ──► Deploy to production
```

---

## 5. Customization

- **Different Python versions:** edit the `matrix.python-version` list in `ci.yml`.
- **Different deploy target:** replace the `appleboy/ssh-action` steps in `cd.yml` with the appropriate action (e.g. Docker, Azure Web Apps, AWS S3/EC2).
- **Skip tests in CD:** remove the "Run tests (deployment gate)" step — not recommended.
- **Add code coverage:** add `pytest-cov` to `requirements.txt` and use `python -m pytest --cov=app` in `ci.yml`.
