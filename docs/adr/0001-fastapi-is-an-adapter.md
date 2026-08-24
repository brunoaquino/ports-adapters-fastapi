# ADR 0001 — FastAPI is an adapter, not the application

- Status: Accepted
- Date: 2026-08-24
- Decider: Bruno Carvalho de Aquino

## Context

Python services often start as a FastAPI module: handlers import SQLAlchemy
models, rules live in the route, and "the app" *is* the framework. That shape
is cheap on day one and expensive the first time the policy needs a test
without a TestClient, a database, or an ASGI lifespan.

The sibling repository
[`spring-hexagonal-service`](https://github.com/brunoaquino/spring-hexagonal-service)
already proves the same dependency rule in Java: the domain does not know
Spring. Copying that order aggregate into Python would be a second hexagon
with a different compiler. The question here is whether FastAPI can stay at
the edge while a different language — cohort enrollment — stays in the
middle.

## Options considered

1. **Handlers as the application** — `APIRouter` functions load rows, apply
   `if status ==`, return dicts. Fast to sketch. Policy is untestable without
   HTTP.
2. **SQLAlchemy models as the aggregate** — the table *is* the domain. A
   column rename becomes a business rename. Tests need a session.
3. **Ports at the edge** — use cases depend on protocols. FastAPI maps HTTP
   to commands. A memory adapter (or a future SQLAlchemy mapper) implements
   the same port. Tests construct the use case with fakes.

## Decision

Keep FastAPI and any ORM **outside** `domain/` and `application/`. The
composition root wires adapters once. Use-case tests do not import
`fastapi` or `TestClient`.

Enrollment (confirm / waitlist / withdraw / promote) stays one process.
Hexagonal architecture here is a *shape* decision — dependency direction —
not a reason to extract the waitlist into a second service.

## Consequences

- A reviewer can read the policy in `application/` without knowing Starlette.
- Swapping the store is a new outbound adapter, not a domain rewrite.
- `Depends()` is not a composition root. Hidden constructor graphs in every
  route are how the locator comes back.
- A transactional boundary (count confirmed seats + insert) still belongs in
  the adapter when the store is shared. Ports do not remove isolation needs.

See the README for what this repository is not.
