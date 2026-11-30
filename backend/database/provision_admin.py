"""
One-time, non-destructive production administrator provisioning script.

Connects exclusively via `DIRECT_DATABASE_URL` using the existing SQLAlchemy
`SessionLocal`, `User` model, and `get_password_hash()` helper. Never seeds
sample data, never modifies existing accounts, and never prints secrets or URLs.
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

MAX_PASSWORD_ATTEMPTS = 3
MIN_PASSWORD_LENGTH = 8


class HiddenInputUnsupportedError(RuntimeError):
    """Raised when the host terminal cannot guarantee non-echoed password input."""


def _read_hidden_password(prompt: str) -> str:
    """
    Reads a password strictly with hidden input via `getpass.getpass()`.
    Treats `GetPassWarning` (echo fallback) and non-TTY handles as errors so
    passwords are never accidentally echoed in unsupported integrated terminals.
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

    raw_email = input("Administrator email: ").strip()
    email = raw_email.lower()
    if not email or "@" not in email or "." not in email.split("@", 1)[-1]:
        print("[FAILED] Invalid administrator email address.")
        return 1

    try:
        from pydantic import EmailStr, TypeAdapter, ValidationError

        TypeAdapter(EmailStr).validate_python(email)
    except ValidationError:
        print("[FAILED] Email address failed strict RFC validation.")
        return 1
    except ImportError:
        pass

    full_name = input("Full name: ").strip()
    if not full_name:
        print("[FAILED] Full name cannot be empty.")
        return 1

    password = ""
    confirm_password = ""
    matched = False
    try:
        for attempt in range(1, MAX_PASSWORD_ATTEMPTS + 1):
            password = _read_hidden_password("Password (minimum 8 characters, hidden): ")
            confirm_password = _read_hidden_password("Confirm password (hidden): ")

            if password != confirm_password:
                remaining = MAX_PASSWORD_ATTEMPTS - attempt
                print(
                    f"[WARNING] Passwords did not match (attempt {attempt}/{MAX_PASSWORD_ATTEMPTS}). "
                    "Do not paste extra newlines or trailing characters; type both entries carefully."
                )
                password = ""
                confirm_password = ""
                if remaining > 0:
                    print(f"Please re-enter the password and confirmation ({remaining} attempt(s) remaining).")
                continue

            if len(password) < MIN_PASSWORD_LENGTH:
                remaining = MAX_PASSWORD_ATTEMPTS - attempt
                print(
                    f"[WARNING] Password did not meet the minimum 8-character policy "
                    f"(attempt {attempt}/{MAX_PASSWORD_ATTEMPTS})."
                )
                password = ""
                confirm_password = ""
                if remaining > 0:
                    print(f"Please choose a longer password ({remaining} attempt(s) remaining).")
                continue

            matched = True
            break
    except HiddenInputUnsupportedError:
        password = ""
        confirm_password = ""
        print("[FAILED] Hidden password input (`getpass`) is not supported properly in this terminal.")
        print(
            "Please open a standard Windows PowerShell window (outside the IDE integrated terminal), "
            "navigate to the repository root, set $env:DIRECT_DATABASE_URL, and run: "
            "python -m backend.database.provision_admin"
        )
        return 1

    if not matched:
        print(f"[FAILED] Password confirmation failed after {MAX_PASSWORD_ATTEMPTS} attempts. Aborting without changes.")
        return 1

    try:
        from backend.auth.security import get_password_hash
        from backend.database.models import User
        from backend.database.session import IS_SQLITE_FALLBACK, SessionLocal
    except Exception as exc:
        print(f"[FAILED] Unable to initialize PostgreSQL database connection ({type(exc).__name__}).")
        return 1

    if IS_SQLITE_FALLBACK:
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
            full_name=full_name,
            role="administrator",
            is_active=True,
        )
        db.add(admin_user)
        db.commit()
        print(f"[SUCCESS] Provisioned active administrator account '{email}' (role=administrator).")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"[FAILED] Failed to provision administrator account ({type(exc).__name__}).")
        return 1
    finally:
        # Clear sensitive locals before exit
        password = ""
        confirm_password = ""
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
