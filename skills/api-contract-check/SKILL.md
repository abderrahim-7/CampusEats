---
description: Use before changing, removing, renaming, or adding
  compatibility-breaking behavior to any REST API route, request or
  response schema, authentication requirement, or RabbitMQ event in
  CampusEats. Also use when a ticket may affect an API or event
  contract, or when changing a service that calls another service's API
  or consumes another service's event. Identify all affected producer
  and consumer services, inspect their usage, and report potential
  breaking changes before implementation.
name: api-contract-check
---

# API Contract Check

Use this skill before implementing a ticket that changes an existing
route, API request or response, authentication behavior, or asynchronous
event contract. Also use it when a change to one service could affect
another service.

## 1. Identify the contract being changed

From the Jira ticket and the supplied repository files, identify:

-   The service that owns the route or publishes the event.
-   The HTTP method and route, or the RabbitMQ exchange, routing key,
    and event name.
-   The current request, response, or event payload schema.
-   Any authentication or identity headers involved.
-   The proposed change and its acceptance criteria.

If the contract or intended change is unclear, stop and ask focused
clarification questions. Do not invent a contract.

## 2. Find every dependent service

Inspect the repository using the GitHub connector when it is available.
Search source code, configuration, tests, and documentation for:

-   Calls to the affected REST route or service base URL.
-   References to the affected request or response fields.
-   RabbitMQ publishers and consumers using the affected exchange,
    routing key, or event name.
-   Shared schemas, environment variables, gateway routing rules, and
    relevant tests.

If GitHub access is unavailable or the necessary files are not attached,
ask the user to provide the relevant files or enable the connector. Do
not claim that all dependencies have been checked when the repository
could not be inspected.

For each dependency, record: - The dependent service. - The file and
code location, if available. - Whether it calls the route, consumes the
event, or relies on a shared field/configuration. - Exactly what data or
behavior it expects.

Do not assume that a service has no dependencies merely because none are
visible in the files provided.

## 3. Check compatibility

Compare the current contract with the proposed contract. Consider at
least:

### REST APIs

-   HTTP method, path, path parameters, and query parameters.
-   Required versus optional request fields and their types.
-   Response status codes, response fields, and field types.
-   Error response format and error codes.
-   Authentication requirements and trusted identity headers.
-   Whether existing callers remain compatible.

### RabbitMQ events

-   Exchange, routing key, event name, and delivery expectations.
-   Required and optional payload fields and their types.
-   Whether existing consumers can still parse and process the event.
-   Whether the publisher and every consumer agree on the schema.

Classify each finding as: - **Breaking** --- an existing consumer is
likely to fail or behave incorrectly. - **Potentially breaking** ---
compatibility depends on an assumption that must be verified. -
**Non-breaking** --- existing consumers should continue to work.

## 4. Report before implementation

Before writing or changing code, provide a concise impact report
containing:

1.  **Contract change:** what is changing and where it is owned.
2.  **Dependents found:** every caller or consumer identified, with file
    references where possible.
3.  **Impact:** what could break for each dependent and why.
4.  **Missing evidence:** files, services, or connector access still
    needed to complete the check.
5.  **Recommendation:** a backward-compatible approach, or a coordinated
    change plan listing the services that must change together.
6.  **Tests required:** contract tests or consumer tests that should
    verify compatibility.

If no dependents are found, state where you searched and explicitly
qualify the result based on the files and access available.

## 5. Wait for approval

Do not implement the contract change until the user has reviewed the
impact report and approved the approach. If the Jira acceptance criteria
are ambiguous, ask questions before proposing implementation.

After approval, follow the project's `CLAUDE.md` conventions and the
applicable ticket workflow. Keep changes within the ticket's scope. Add
or update tests for the changed contract and affected consumers.

## 6. CampusEats architecture constraints

-   Services communicate over REST using their configured service URLs,
    never through the API gateway for service-to-service calls.
-   Each service owns its own database. Never solve a contract issue by
    having one service read another service's database.
-   The gateway validates JWTs, removes client-supplied `X-User-Id`, and
    sets `X-User-Id` from the token. Services trust this
    gateway-provided header and do not decode JWTs themselves.
-   Asynchronous events use the RabbitMQ exchange `campuseats.events`.
-   Follow the routes, error format, technology versions, and other
    conventions defined in the current `CLAUDE.md`. If this skill and
    `CLAUDE.md` appear to conflict, point out the conflict and ask the
    user rather than silently choosing.
