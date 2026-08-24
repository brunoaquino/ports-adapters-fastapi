# ports-adapters-fastapi

FastAPI is an inbound adapter. The domain does not import it.

This repository is a Python 3.11+ service for **cohort enrollment**: enroll,
withdraw, get. Capacity fills, overflow goes to a waitlist, a withdrawal
promotes the oldest waiter. Use cases run against fakes. HTTP is a
translation.

It complements
[`spring-hexagonal-service`](https://github.com/brunoaquino/spring-hexagonal-service)
— same dependency rule, different language, different bounded context. That
repo is Java orders. This one is not a port of that aggregate.

The production HTTP edge (OIDC, `/ready`, structured logs) lives in
[`fastapi-platform-service`](https://github.com/brunoaquino/fastapi-platform-service).
This repo is the *shape*.

Author: **Bruno Carvalho de Aquino** — Solutions Architect & Head of Architecture.

## Problem

A FastAPI tutorial puts rules in the handler and SQLAlchemy models in the
route. The first test that needs a policy without a `TestClient` starts a
session, an ASGI lifespan, and a lie: "the application" was the framework.

Hexagonal architecture is often sold as a folder named `core`. Used that way
it becomes packaging: protocols everywhere, the same `if status ==` still
sitting next to `Depends()`.

The useful move is the opposite. Draw the **language** first. Enroll /
waitlist / withdraw / promote are one conversation. Ports exist so that
conversation can be tested without Starlette and without an ORM — not so
each port can be a container.

## Constraints

- Python 3.11+. `pyproject.toml`. Typed modules. One package.
- `domain/` and `application/` have **no** FastAPI, Starlette, Pydantic, or
  SQLAlchemy imports. CI fails if they appear (`tests/test_architecture.py`).
- Persistence is an adapter. The default store is in-memory on purpose. A
  SQLAlchemy table would implement the same `EnrollmentRepository` port and
  map a **record**, not the aggregate.
- No invented learning platform. No payments, no email, no outbox. Those
  are other contexts.
- Tests of the policy construct the use case with fakes. They do not boot
  the app.

## Shape

```text
            HTTP  /v1/enrollments
                    |
                    v
            inbound adapter (FastAPI)
                    |
                    v
              use case  ----->  domain (Enrollment, Cohort)
                    |
                    v
            EnrollmentRepository / CohortCatalog  (ports)
                    |
                    v
         outbound adapter
           (in-memory record)
```

```text
enrollment/
  domain/                 Enrollment, Cohort, ids, errors
  application/
    port/inbound          commands, views, use-case protocols
    port/outbound         repository, catalog, clock, ids
    *                     enroll, withdraw, get
  adapter/inbound         FastAPI mapping
  adapter/outbound        InMemory record + system clock
  composition.py          composition root
```

The persistence model is `EnrollmentRecord`, not `Enrollment`. Mapping sits
in the adapter so a future column rename does not become a domain rename.

Decision record: [`docs/adr/0001-fastapi-is-an-adapter.md`](docs/adr/0001-fastapi-is-an-adapter.md).

## Domain rules

| Command | Condition | Result |
|---|---|---|
| enroll | confirmed below capacity | `CONFIRMED` |
| enroll | cohort is full | `WAITLISTED` |
| enroll | same applicant already active in the cohort | `DuplicateEnrollment` (HTTP 409) |
| enroll | unknown cohort | `CohortNotFound` (HTTP 404) |
| withdraw | `CONFIRMED` | `WITHDRAWN`, oldest waiter promoted |
| withdraw | `WAITLISTED` | `WITHDRAWN`, no promotion |
| withdraw | already `WITHDRAWN` | `InvalidEnrollmentState` (HTTP 409) |

A withdrawn applicant may enroll again. That is a new enrollment, not a
resurrection of the old row.

Promotion is FIFO by `enrolled_at`. I would not hide it in the HTTP layer:
the waiter must move even if the caller never reads the waitlist.

## HTTP

```
POST /v1/enrollments
GET  /v1/enrollments/{id}
POST /v1/enrollments/{id}/withdraw
GET  /health
```

Seeded lab cohorts: `cohort-python-101` (capacity 2), `cohort-sre-lab`
(capacity 1).

```bash
curl -sS -X POST http://127.0.0.1:8000/v1/enrollments \
  -H 'content-type: application/json' \
  -d '{"cohort_id":"cohort-sre-lab","applicant_id":"ana"}'
```

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ports-adapters-fastapi
```

Use-case tests construct `EnrollApplicant` / `WithdrawEnrollment` with
`FakeEnrollmentRepository`, `FakeCohortCatalog`, `FakeClock`. They do not
import `TestClient`. The HTTP test does, because that is the adapter under
test.

## When I would not copy the Java hexagon

`spring-hexagonal-service` already answers "ports in Spring". A second
orders service in Python would prove the author can translate types, not
that FastAPI can stay at the edge.

I keep this repo when I need to show:

1. **The same rule in Python of production** — domain without framework
   imports, enforced by a test, not a slide.
2. **A different language** — waitlist promotion is not `place / pay /
   cancel`.
3. **Fakes at the use case** — the proof is `tests/test_*_use_case.py`,
   not a green TestClient suite that re-implements the policy.

OIDC, readiness, and JSON logs are a different thesis. See
`fastapi-platform-service`.

## What this repository is not

- **Not a second Java hexagon.** No order aggregate, no Spring names.
- **Not a platform service.** No OIDC hook, no `/ready`, no job runner.
- **Not a production SIS.** No auth, no payments, no transactional outbox,
  no multi-tenant row filter. Those are listed so nobody pretends the
  hexagon replaced them.
- **Not a claim that folders equal architecture.** Hexagonal without an
  invariant is extra types.

## What I would not do

- I would not start with a SQLAlchemy model as the aggregate. The table is
  a translation. A future `sqlalchemy` extra would implement the same port.
- I would not put `Depends()` on every route and call that inversion. The
  composition root in `composition.py` is the point.
- I would not extract the waitlist into a second process because the README
  said "ports". Promotion is part of this language.
- I would not hide a 409 behind a generic 500. The caller needs the state
  machine, not a stack trace.
- I would not skip the transactional boundary when the store is shared.
  Count-confirmed + insert is one write set. Ports do not remove isolation.

## License

Apache License 2.0. See [LICENSE](LICENSE).
