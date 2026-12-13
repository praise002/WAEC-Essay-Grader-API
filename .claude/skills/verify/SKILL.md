---
name: verify
description: Check that the WAEC grader meets task.md and docs/spec.md. Use when asked to verify, audit or confirm it is ready. Reports only.
---

# Verify

1. For each requirement in `docs/spec.md`, confirm its named test exists and passes (`pytest -v`).
2. For each item in `task.md`, point to the code, test or README section that meets it.
3. Run `python -m scripts.evaluate` if `.env` has a key, and report every mismatch.
4. Security pass: check the Safety table in the README, and confirm no secret is tracked by git.
5. Report findings by severity. Do not fix code unless asked.
