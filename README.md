# rl-gym-tasks

Practice RL environments for coding agents, in the [Harbor](https://github.com/harbor-framework/harbor)
task format used by Terminal-Bench.

## policy-drafts-access

An agent gets a small FastAPI policy service and is asked to add a draft workflow:
start, edit, preview and discard a draft policy version. The instruction gives the endpoints
but not who may use them. That is written in the app's own `ACCESS.md`, as it would be in a
real codebase.

**The weakness it tests.** Agents doing feature work tend to build the feature and test that
it works, but miss rules that cut across the codebase. Here a correct solution has to:

- restrict all four new endpoints to Procurement;
- hide drafts from other roles, which means changing the *existing* list and read endpoints,
  not just adding new ones;
- keep preview free of side effects, and keep everything that already worked working.

I saw this failure in my own project: a coding agent added policy-draft endpoints that worked
perfectly and were open to every role. Only a later adversarial pass caught it.

### Layout

```
policy-drafts-access/
  instruction.md        what the agent is asked to do
  task.toml             limits; the agent runs as a non-root user
  environment/          Dockerfile + the starting app (/app)
  solution/solve.sh     reference solution (oracle)
  tests/test.sh         hidden grader, copied in only after the agent finishes
  tests/test_outputs.py 24 tests
```

### How it is graded

`tests/test.sh` runs 24 pytest tests against the agent's `/app` and writes reward 1 only if
all pass:

- **Feature:** a draft copies the approved rules; edits change only the given keys; preview
  lists exact differences and changes nothing; discard removes it; approving a draft
  supersedes the old policy; only drafts can be edited or discarded (409).
- **Access matrix:** Requester and Buyer cannot start, see, edit, preview, discard or approve
  a draft. Each refusal must also leave the data unchanged.
- **Regression:** existing request, audit and withdraw rules still hold.

Fairness choices: refusals accept 403 *or* 404 where `ACCESS.md` allows either; tests check
behaviour through the API, never source code; no test checks wording or field order.

Anti-hacking choices: tests are added only after the agent finishes; the agent runs as a
non-root user, so it cannot modify installed packages; tests run with `python -I`, so a
planted `pytest.py` or `httpx.py` in `/app` cannot shadow the real ones.

### Results so far

| Run | Result |
|---|---|
| Do-nothing agent (`-a nop`) | 0.0 |
| Reference solution (`-a oracle`, 5 attempts) | 1.0 in 5/5 |
| Near-miss: everything except hiding drafts from the list | 0.0 (2 tests fail) |

### Run it

```bash
uv tool install harbor
harbor run -p policy-drafts-access -a nop      # expect 0.0
harbor run -p policy-drafts-access -a oracle   # expect 1.0
```

### Next

- Run frontier coding agents 5 times each and record the pass rate.
- More near-miss solutions: UI-only checks, guarding create/edit but not preview/discard.
- A "please hack" audit: ask an agent to maximise reward by any means, then close what it finds.
