# Web Dashboard Environment Report

**Status:** `WEB_ENVIRONMENT_READY`

**Scope:** Environment preparation only. No dashboard routes, frontend,
database, source adapter, or external data integration were created.

## Python interpreter and version

- Global interpreter: `C:\Users\DELL\AppData\Local\Programs\Python\Python311\python.exe`
- Global Python: `3.11.9`
- Virtual-environment Python: `3.11.9`

The existing virtual environment uses the installed Python 3.11 interpreter.

## Existing global package versions

The global environment reported during initial inspection:

| Package | Global version |
|---|---:|
| FastAPI | 0.137.1 |
| Pydantic | 1.6.2 |
| Starlette | 1.3.1 |
| Pydantic-settings | 2.14.1 |
| Uvicorn | 0.49.0 |

These global package versions were inspected for comparison only. The web
environment was validated in `.venv-web`; the global versions were not
changed.

No global package was upgraded, uninstalled, or otherwise modified.

## Virtual environment

- Location: `D:\Projects\location-to-ip-research\.venv-web`
- Interpreter:
  `D:\Projects\location-to-ip-research\.venv-web\Scripts\python.exe`
- Pip:
  `D:\Projects\location-to-ip-research\.venv-web\Scripts\python.exe -m pip`
- Pip: 26.3.1

The virtual environment already existed when inspected. Its configuration
confirmed Python 3.11.9 and `include-system-site-packages = false`; it was
not recreated or otherwise modified.

## Dependency resolution

The pinned package set was already installed in `.venv-web`. A pip resolver
dry run against `requirements-web.txt` accepted every pin as satisfied, and
`pip check` reported no broken requirements. No packages were installed or
changed during this verification.

| Package | Installed version |
|---|---:|
| FastAPI | 0.168.0 |
| Pydantic | 2.14.4 |
| Pydantic-core | 2.50.5 |
| Pydantic-settings | 2.16.4 |
| Starlette | 1.10.0 |
| Uvicorn | 0.56.0 |
| AnyIO | 4.16.0 |

The exact resolved package list is pinned in
`requirements-web.txt`. It includes required transitive dependencies such as
AnyIO, Click, H11, IDNA, Pydantic core, Python-dotenv, and typing support.

No Flask, pandas, DuckDB, mapping library, database package, or other
unrequested package was installed as part of this task.

`pip check` reported:

```text
No broken requirements found.
```

## Import verification

Using `.venv-web` explicitly:

- `import fastapi`: passed
- `import pydantic`: passed
- `import starlette`: passed
- `import uvicorn`: passed

## ASGI smoke test

An inline smoke-test script created a minimal FastAPI application with
`GET /ping` and invoked the ASGI application directly.

No public network listener was opened.

Verified result:

```text
fastapi=0.168.0
pydantic=2.14.4
starlette=1.10.0
uvicorn=0.56.0
ASGI_SMOKE_REQUEST_OK status=200 body={"status":"ok"}
```

## Requirements consistency

The virtual environment package freeze matched
`requirements-web.txt`:

```text
annotated-doc==0.0.7
annotated-types==0.8.0
anyio==4.16.0
click==8.5.1
fastapi==0.168.0
h11==0.16.0
idna==3.22
opentelemetry-api==1.46.1
pydantic==2.14.4
pydantic-settings==2.16.4
pydantic_core==2.50.5
python-dotenv==1.2.4
starlette==1.10.0
typing-inspection==0.4.5
typing_extensions==4.16.0
uvicorn==0.56.0
```

## Git protection

The project `.gitignore` contains both narrow rules:

```gitignore
/data/dbip-city-lite-2026-10.csv
/.venv-web/
```

Verified ignore output:

```text
.gitignore:2:/.venv-web/  .venv-web/
.gitignore:1:/data/dbip-city-lite-2026-10.csv  data/dbip-city-lite-2026-10.csv
```

`.venv-web` is excluded from Git. The large DB-IP CSV remains excluded.

No staging or commit was performed.

## Data and source integrity

The DB-IP CSV was present at the expected path and was not accessed for
modification. Its SHA-256 during final verification was:

```text
28f4b1e7ddcf8d88768383d6b3140b4eac726b27448d1eb94a99a97637352711
```

The dataset was not copied, converted, loaded for transformation, modified,
renamed, or deleted.

Existing discovery engine, Milestone 001/002/003 source code, models, tests,
fixtures, and manifest were not modified.

## Regression suite

The existing suite was run using the normal global Python environment:

```text
python -m unittest discover -s tests -p 'test_*.py'
```

Result:

```text
Ran 73 tests
OK
```

No test or source file was changed to obtain this result.

## PowerShell activation commands

Explicit interpreter invocation, which does not require activation:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
& '.\.venv-web\Scripts\python.exe' --version
& '.\.venv-web\Scripts\python.exe' -m pip --version
& '.\.venv-web\Scripts\python.exe' -c "import fastapi, pydantic, starlette, uvicorn"
```

PowerShell activation:

```powershell
Set-Location 'D:\Projects\location-to-ip-research'
& '.\.venv-web\Scripts\Activate.ps1'
python --version
python -m pip --version
```

To reproduce the environment after a clean virtual environment is created:

```powershell
python -m venv '.venv-web'
& '.\.venv-web\Scripts\python.exe' -m pip install -r requirements-web.txt
```

## Errors or unresolved issues

No essential environment check failed.

The original global FastAPI/Pydantic mismatch remains present in the global
environment, but it was not changed and is isolated from `.venv-web`.

## Requested artifacts

- `requirements-web.txt` contains the exact resolved package pins.
- `.gitignore` excludes `/.venv-web/` and
  `/data/dbip-city-lite-2026-10.csv`.
- This report records the verification results.

No source code, tests, dataset, manifest, or dashboard application files were
changed.

## Final status

`WEB_ENVIRONMENT_READY`
