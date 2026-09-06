# Contributing Guidelines

Thank you for contributing to the Global Pandemic Intelligence System (GPIS). To maintain WHO-grade software standards, all contributions must follow this workflow.

---

## 🛠️ 1. Code Standards & Branching

* **Branch Naming**: Feature branches should use:
  * `feature/issue-title`
  * `bugfix/issue-title`
  * `hotfix/issue-title`
* **Commit Messages**: Enforce conventional commits style:
  * `feat: add vaccine intelligence component`
  * `fix: handle Mapbox GL token fallback`
  * `docs: update deployment guidelines`

---

## 🧪 2. Local Testing Requirements

Before opening a Pull Request, all developers must verify code health locally:

### A. Python Backend Verification
Ensure all FastAPI endpoints and models pass the Pytest suite:
```bash
pytest backend/
```

### B. Frontend Compilation Verification
TypeScript compilation and Next.js production builds must pass with zero warnings:
```bash
cd frontend/
npx tsc --noEmit
npm run build
```

---

## 🚀 3. Pull Request & Review Process

1. Open a Pull Request targeting the `main` branch.
2. The GitHub Actions CI/CD pipeline will automatically run type checks, builds, and test suites.
3. PRs require approval from at least one core architect.
4. Once checks pass and approval is granted, the branch is merged and deployed automatically to the production staging environment.
