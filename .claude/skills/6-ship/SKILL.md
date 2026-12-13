---
name: 6-ship
description: Final checks before submitting the WAEC grader. Use after verify.
---

# Ship

1. Fresh clone, install `requirements-dev.txt`, run `pytest`.
2. Start the server and send one real `POST /grade` request.
3. Confirm `.env` is not tracked and the README commands work as written.
4. Push, then open the GitHub link while signed out to confirm it is public.
