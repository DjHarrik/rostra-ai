# REST API design

**Status: planned.** FastAPI will generate the OpenAPI document from the code in Phase 3, and that becomes the exact reference. This file explains the intent.

Base path `/v1`. JSON in and out. Times are ISO 8601 in UTC.

## Endpoints

| Method | Path | Success | Purpose |
|---|---|---|---|
| GET | `/auth/google/start`, `/auth/google/callback` | 302 | Sign in |
| POST | `/auth/logout` | 204 | End this session |
| GET, PATCH | `/me` | 200 | Profile |
| POST | `/me/consents` | 201 | Accept a privacy notice version |
| POST | `/me/exports` | 202 | Prepare a data export |
| DELETE | `/me` | 202 | Delete account |
| GET | `/interview-options` | 200 | Categories, levels, durations |
| POST | `/interviews` | 201 | Create |
| GET | `/interviews` | 200 | History |
| GET | `/interviews/{id}` | 200 | Details and transcript |
| POST | `/interviews/{id}/ready` | 200 | Device check passed |
| POST | `/interviews/{id}/connection-tickets` | 201 | One-time live connection pass |
| POST | `/interviews/{id}/turns` | 200 stream | Send an answer as text |
| POST | `/interviews/{id}/pause`, `/resume`, `/end` | 200 | Control |
| DELETE | `/interviews/{id}` | 204 | Delete one interview |
| GET | `/interviews/{id}/report` | 200 | Report or its status |
| POST | `/interviews/{id}/report/retries` | 202 | Retry a failed report |
| PATCH | `/interviews/{id}/turns/{turn_id}` | 200 | Correct a transcript |
| POST | `/interviews/{id}/turns/{turn_id}/retries` | 201 | Practise a question again |
| GET | `/dashboard` | 200 | Progress summary |
| GET | `/usage` | 200 | Quota |
| POST | `/documents` | 201 | Upload resume or job description (Phase 7) |
| GET | `/health/live`, `/health/ready` | 200 | Is it running? Can it serve? |

## Examples

**Create an interview**

```http
POST /v1/interviews
Idempotency-Key: 6f1c1a52-7a0e-4b53-9a37-0d5b7f7e2c11

{ "category": "python", "level": "junior", "difficulty": 2, "duration_minutes": 20 }
```

```http
201 Created

{ "id": "0198...", "status": "CREATED", "remaining_ms": 1200000 }
```

**Read a report that is not ready.** The request worked, so the status is 200 and the body says what is happening:

```json
{ "status": "GENERATING", "retry_after_ms": 3000 }
```

**History**

```json
{ "items": [{ "id": "0198...", "category": "python", "score": 68 }], "next_cursor": "eyJ..." }
```

**Errors** always have one shape, based on RFC 9457:

```json
{
  "type": "https://example.com/errors/active-interview-exists",
  "title": "You already have an interview in progress",
  "status": 409,
  "code": "active_interview_exists",
  "request_id": "req_01J...",
  "interview_id": "0198..."
}
```

Programs read `code`. People read `title`. Support uses `request_id`.

## Status codes

| Code | Meaning here |
|---|---|
| 200, 201, 202, 204 | Done; created; accepted for later; done with nothing to return |
| 400, 422 | Malformed; well-formed but not allowed, such as a 500 minute interview |
| 401 | We do not know who you are |
| 403 | We know, and you may not (for example, no consent given) |
| 404 | Not found, **or belongs to someone else**. We do not reveal which |
| 409 | Conflicts with the current state |
| 429 | Too many requests or quota used; includes `Retry-After` when waiting helps |
| 503 | New interviews are paused, or a provider is down |

## Rules explained

**Authentication** asks "who are you?": a secure cookie holding a random session token. **Authorisation** asks "may you do this?": every query includes `user_id`. The safe pattern is `WHERE id = :id AND user_id = :me`, never load first and check later.

**Idempotency** means repeating a request has the same effect as doing it once. A user on slow Wi-Fi clicks twice; both requests carry the same key; the second gets the first's saved reply. Same key with different content returns 422. Required on every POST that creates something or costs money.

**CSRF** (another site making your browser send a request): the cookie is `SameSite=Lax`, and every changing request must have our own `Origin`.

**Pagination** uses a cursor: "20 items after this one". Limit 20, maximum 50.

**Rate limits (starting values):** 60 requests a minute per user; 10 sign-in attempts a minute per IP address; 5 interview creations an hour.

**Timeouts and retries:** browsers retry only GETs and requests with an idempotency key, waiting 0.5, 1, then 2 seconds plus a random amount. Without the randomness, all clients retry together and knock the server over again. This is called a *thundering herd*.

**Prototype turn endpoint:** `POST /turns` accepts `{ "client_answer_id", "text", "source": "voice" | "typed" }` and streams Server-Sent Events: `text.delta`, then `turn.completed`. In Phase 6 voice moves to the [WebSocket](realtime-protocol.md), and this remains as the accessible text path.

**Versions:** adding fields is safe. Removing or renaming needs `/v2`.
