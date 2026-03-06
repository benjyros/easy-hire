# EasyHire Setup (Team)

## 1. First Time After Clone

```bash
git clone https://github.com/benjyros/easy-hire.git
cd easy-hire
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Run API:

```bash
uvicorn easyhire.main:app --reload --app-dir src
```

Run API + NiceGUI UI:

```bash
uvicorn easyhire.ui_app:app --reload --app-dir src
```

Optional NiceGUI/FastAPI bootstrap env vars:

```bash
export EASYHIRE_UI_MOUNT_PATH="/"
export EASYHIRE_UI_STORAGE_SECRET="replace-me-in-production"
export EASYHIRE_UI_SHOW_WELCOME_MESSAGE="false"
```

## 2. Daily Start (Already Setup Once)

```bash
cd easy-hire
source .venv/bin/activate
uvicorn easyhire.ui_app:app --reload --app-dir src
```

## 3. After `git pull`

Always run this once after pulling:

```bash
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Reason: maybe someone changed dependencies or code behavior.

## 4. Team Dependency Rule

When adding a package:

1. Install it in your venv: `pip install <package>`
2. Add it to `requirements.txt`
3. Run `pip install -r requirements.txt`
4. Run tests
5. Commit code + `requirements.txt`

## 5. What To Push

Push:

- `src/` code
- `tests/`
- `alembic/versions/` migrations
- `requirements.txt`
- `README.md` and this file

Do not push:

- `.venv/`
- `__pycache__/`
- local DB files in `data/sqlite/`
- secrets in `.env`

(These are already covered by `.gitignore`.)

## 6. Minimal Git Workflow (3 Teammates)

For every task:

```bash
git checkout -b feat/<short-name>
# code + test
git add .
git commit -m "feat: <what changed>"
git push -u origin feat/<short-name>
```

Then open a PR and get 1 teammate review before merge.

Keep PRs small and focused.
