# Running the Unit Tests

1) From your project root (the folder containing `app/`), create/activate a venv:
   - Windows PowerShell:
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\activate
     ```
2) Install app deps, then test deps:
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```
3) **If you didn't apply the `rate_limit.py` fallback patch**, please do it now (Redis-free mode).
   Otherwise tests that start the app can fail on startup.
   - In short: if `REDIS_URL` is not set, use the in-memory limiter and DO NOT call FastAPILimiter.init() without Redis.

4) Copy the `tests/` folder from this package into your project root,
   next to `app/` so the structure looks like:
   ```
   email-lookup-service/
     app/
     tests/
     requirements.txt
     ...
   ```

5) Run:
   ```bash
   pytest -q
   ```

## Notes
- Tests use a **temporary SQLite** file in `tmp_path` and set `PROMETHEUS_ENABLED=false`.
- Tests **mock all network** with `respx` and replace providers with a DummyProvider in API tests.
- No Redis needed for tests (they hit the memory fallback rate limiter).
