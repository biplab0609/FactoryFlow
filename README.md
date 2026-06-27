# FactoryFlow Mobile

FactoryFlow is a cross-platform factory operations app built with Python and Kivy. The included data is a polished offline demo; replacing `DemoRepository` with `ApiRepository` connects it to the ASP.NET Core API specified in the SRS.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Demo login: any valid email and a password of at least 6 characters.

## Run the web app

```powershell
python -m pip install -r requirements.txt
python run_web.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The interactive REST API documentation is available at [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs).

Web demo accounts (all use password `factory123`):

| Email | Role |
| --- | --- |
| `admin@factoryflow.com` | Admin |
| `employee@factoryflow.com` | Employee |
| `client@factoryflow.com` | Client |
| `manager@factoryflow.com` | Employee alias |
| `owner@factoryflow.com` | Admin alias |
| `inventory@factoryflow.com` | Employee alias |

## Current feature scope

- Role-based access for admin, employee, and client users.
- Client onboarding and employee onboarding from the web app.
- Order add and edit flows for production staff.
- Task status, priority, assignee, and due-date updates.
- Inventory summary updates for stock counts and daily movement.

## Android release

Use Buildozer on Linux/WSL (Kivy's supported Android build path):

```bash
pip install buildozer
buildozer android debug
```

Set `FACTORYFLOW_API_URL` to use the REST login endpoint; the app otherwise runs in self-contained demo mode. Passwords are never written to disk.

## Project structure

- `factoryflow/models.py` — typed domain models
- `factoryflow/services/repository.py` — demo repository and REST-ready contract
- `factoryflow/services/auth.py` — token-aware authentication client
- `factoryflow/app.py` — responsive Kivy UI and navigation
