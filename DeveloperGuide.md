# Developer Setup & Contribution Guide

This guide details steps to configure your local sandbox, execute tests, compile bundles, and manage database schema migrations.

---

## 🛠️ 1. Sandboxed Local Environment Setup

### A. Prerequisites
* **Python**: Version `3.11` or higher.
* **Node.js**: Version `18` or higher (with `npm`).
* **Database**: PostgreSQL (optional; falls back to SQLite automatically if connection times out).

### B. Setting up the Backend
1. Navigate to the `backend` directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On macOS/Linux:
   source venv/bin/activate
   # On Windows:
   venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the FastAPI development server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   *The server mounts Swagger documentation at [http://localhost:8000/docs](http://localhost:8000/docs).*

### C. Setting up the Frontend
1. Navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```
2. Install npm modules:
   ```bash
   npm install --legacy-peer-deps
   ```
3. Launch the hot-reloading Next.js dev server:
   ```bash
   npm run dev
   ```
   *Access the EOC command console locally at [http://localhost:3000](http://localhost:3000).*

---

## 🧪 2. Testing & Quality Assurance

GPIS enforces 100% pass targets before production releases:

### Run Backend Pytest Suite
```bash
# Execute from root or backend folder
pytest
```

### Run Frontend Static Type Verification
```bash
# Execute inside frontend folder
npx tsc --noEmit
```

### Run Frontend Production Compile Test
```bash
# Execute inside frontend folder
npm run build
```

---

## 🗃️ 3. Managing Database Migrations (Alembic)

The database schema is managed via SQLAlchemy and Alembic migrations.

### Generate a new migration script
```bash
cd backend
alembic revision --autogenerate -m "describe schema changes here"
```

### Apply pending migrations
```bash
alembic upgrade head
```

### Downgrade schema one version
```bash
alembic downgrade -1
```
