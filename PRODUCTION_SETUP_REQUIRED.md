# Production Setup Required

Provide the following configurations manually to deploy the system to production:

### 1. PostgreSQL Database
* **Provider**: managed PostgreSQL instance (e.g. Supabase, Neon, AWS RDS)
* **Variable**: `DATABASE_URL`
* **Obtain**: From your database provider service credentials dashboard.
* **Paste**: Set as config env variable `DATABASE_URL` in Render.
* **Command**: Run `alembic upgrade head` from the backend workspace.

### 2. Redis Cache
* **Provider**: managed Redis server (e.g. Redis Labs, Upstash)
* **Variable**: `REDIS_URL`
* **Obtain**: From your Redis provider console endpoints dashboard.
* **Paste**: Set as config env variable `REDIS_URL` in Render.

### 3. JWT Secret Key
* **Variable**: `JWT_SECRET_KEY`
* **Obtain**: Generate a cryptographically secure random string (e.g., `openssl rand -hex 32`).
* **Paste**: Set as config env variable `JWT_SECRET_KEY` in Render.

### 4. Backend Host (Render)
* **Provider**: Render (Web Service deployment)
* **Obtain**: Sign up on Render, connect your Git repository, select Docker runtime, and set the environment variables above.
* **Command**: Deploy service to obtain the actual backend URL (e.g. `https://gp-backend.onrender.com`).

### 5. Frontend Host (Vercel)
* **Provider**: Vercel
* **Variable**: `NEXT_PUBLIC_API_URL`
* **Obtain**: Paste the actual backend Render URL.
* **Command**: Deploy Next.js frontend using `vercel deploy` or Vercel dashboard.
