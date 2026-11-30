"""
One-time, non-destructive production demo administrator provisioning script.

Provisions `demo.admin@who.int` (`Demo Administrator`, role=`administrator`) via
`DIRECT_DATABASE_URL` using SQLAlchemy `SessionLocal`, `User`, and
`get_password_hash()`. Never seeds sample data, never modifies existing
accounts, and never prints secrets, hashes, password lengths, or database URLs.
"""
from __future__ import annotations

import getpass
import os
import sys
import uuid
import warnings
from pathlib import Path

# Ensure repository root is importable when invoked directly or via `-m`
_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

ADMIN_EMAIL = "demo.admin@who.int"
ADMIN_FULL_NAME = "Demo Administrator"
ADMIN_ROLE = "administrator"
MIN_PASSWORD_LENGTH = 12


class HiddenInputUnsupportedError(RuntimeError):
    """Raised when the host terminal cannot guarantee non-echoed password input."""


def _read_hidden_password(prompt: str) -> str:
    """
    Reads a password strictly with hidden input via `getpass.getpass()`.
    Treats `GetPassWarning` (echo fallback) and non-TTY handles as errors so
    passwords are never accidentally echoed in unsupported terminals.
    """
    if not sys.stdin or not sys.stdin.isatty():
        raise HiddenInputUnsupportedError("Standard input is not an interactive terminal (TTY).")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            sys.stdout.flush()
            return getpass.getpass(prompt)
    except (getpass.GetPassWarning, EOFError, OSError) as exc:
        raise HiddenInputUnsupportedError("Hidden terminal input is unsupported here.") from exc


def main() -> int:
    direct_url = os.getenv("DIRECT_DATABASE_URL", "").strip()
    if not direct_url:
        print("[FAILED] DIRECT_DATABASE_URL environment variable is not set.")
        return 1

    if not (direct_url.startswith("postgresql://") or direct_url.startswith("postgres://")):
        print("[FAILED] DIRECT_DATABASE_URL must be a PostgreSQL connection string.")
        return 1

    # Bind existing SessionLocal configuration strictly to DIRECT_DATABASE_URL without SQLite fallback
    os.environ["DATABASE_URL"] = direct_url
    os.environ["REQUIRE_POSTGRES"] = "true"
    os.environ.setdefault("DISABLE_BACKGROUND_SCHEDULER", "true")

    if not sys.stdin or not sys.stdin.isatty():
        print("[FAILED] Interactive hidden input is unsupported in this terminal session.")
        print("Open a standalone Windows PowerShell window and run: python -m backend.database.provision_admin")
        return 1

    email = ADMIN_EMAIL.strip().lower()
    print(f"Target administrator account: {email} ({ADMIN_FULL_NAME}, role={ADMIN_ROLE})")

    password = ""
    try:
        password = _read_hidden_password(
            f"Enter password for {email} (minimum {MIN_PASSWORD_LENGTH} characters, hidden): "
        )
    except HiddenInputUnsupportedError:
        password = ""
        print("[FAILED] Hidden password input (`getpass`) is not supported properly in this terminal.")
        print(
            "Please open a standard Windows PowerShell window (outside the IDE integrated terminal), "
            "navigate to the repository root, set $env:DIRECT_DATABASE_URL, and run: "
            "python -m backend.database.provision_admin"
        )
        return 1

    if len(password) < MIN_PASSWORD_LENGTH:
        password = ""
        print(f"[FAILED] Password did not meet the minimum {MIN_PASSWORD_LENGTH}-character policy. Aborting without changes.")
        return 1

    try:
        from backend.auth.security import get_password_hash
        from backend.database.models import User
        from backend.database.session import IS_SQLITE_FALLBACK, SessionLocal
    except Exception as exc:
        password = ""
        print(f"[FAILED] Unable to initialize PostgreSQL database connection ({type(exc).__name__}).")
        return 1

    if IS_SQLITE_FALLBACK:
        password = ""
        print("[FAILED] Refusing to provision administrator in SQLite fallback mode.")
        return 1

    db = SessionLocal()
    try:
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user is not None:
            print(f"[FAILED] Account already exists for '{email}'. Existing account left unchanged.")
            return 1

        hashed_pw = get_password_hash(password)
        admin_user = User(
            id=uuid.uuid4(),
            email=email,
            hashed_password=hashed_pw,
            full_name=ADMIN_FULL_NAME,
            role=ADMIN_ROLE,
            is_active=True,
        )
        db.add(admin_user)
        db.commit()
        print(f"[SUCCESS] Provisioned active administrator account '{email}' (role={ADMIN_ROLE}).")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"[FAILED] Failed to provision administrator account ({type(exc).__name__}).")
        return 1
    finally:
        password = ""
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
