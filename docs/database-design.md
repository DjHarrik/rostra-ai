# Database design

PostgreSQL. **Status: planned.** This SQL is the design; Alembic migrations will be the real source once they exist.

## Conventions

- **Primary keys** are UUIDs, so nobody can guess `/interviews/42` after seeing `/interviews/41`. Version 7 UUIDs sort by time, which keeps indexes compact.
- **Times** are `timestamptz`, stored in UTC.
- **Money** is an integer of millionths of a dollar. Floating point cannot store 0.1 exactly.
- **Statuses** are `text` with a `CHECK`, which is easier to change than a Postgres enum.
- **JSONB** only for data we read as a whole, such as a report body. Anything we filter or count gets a real column.

## Entity relationships

```mermaid
erDiagram
  USERS ||--|| PROFILES : has
  USERS ||--o{ AUTH_IDENTITIES : "signs in with"
  USERS ||--o{ AUTH_SESSIONS : has
  USERS ||--o{ CONSENTS : gives
  USERS ||--o{ DOCUMENTS : uploads
  USERS ||--o{ INTERVIEW_SESSIONS : takes
  TEMPLATES ||--o{ INTERVIEW_SESSIONS : configures
  INTERVIEW_SESSIONS ||--o{ INTERVIEW_TURNS : contains
  QUESTIONS ||--o{ INTERVIEW_TURNS : "asked in"
  INTERVIEW_TURNS ||--o{ TRANSCRIPT_SEGMENTS : "heard as"
  INTERVIEW_SESSIONS ||--o{ REPORTS : produces
  REPORTS ||--o{ TURN_EVALUATIONS : includes
  INTERVIEW_TURNS ||--o{ TURN_EVALUATIONS : "scored by"
  PLANS ||--o{ SUBSCRIPTIONS : defines
  USERS ||--o{ SUBSCRIPTIONS : holds
  USERS ||--o{ USAGE_EVENTS : incurs
  USERS ||--o{ AUDIT_EVENTS : causes
```

`DOCUMENTS` covers both resumes and job descriptions, with a `kind` column, because they have the same lifecycle. `PLANS`, `SUBSCRIPTIONS` and `DOCUMENTS` arrive only in the phase that needs them.

## Core tables

```sql
CREATE TABLE users (
  id           uuid PRIMARY KEY,
  email        text NOT NULL,
  display_name text NOT NULL,
  role         text NOT NULL DEFAULT 'user' CHECK (role IN ('user','admin')),
  created_at   timestamptz NOT NULL DEFAULT now(),
  deleted_at   timestamptz
);
CREATE UNIQUE INDEX users_email_active ON users (lower(email)) WHERE deleted_at IS NULL;

CREATE TABLE profiles (
  user_id          uuid PRIMARY KEY REFERENCES users ON DELETE CASCADE,
  target_role      text,
  experience_level text CHECK (experience_level IN ('fresher','junior','mid','senior')),
  updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE auth_identities (
  id       uuid PRIMARY KEY,
  user_id  uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  provider text NOT NULL,
  subject  text NOT NULL,              -- the provider's permanent ID; emails can change
  UNIQUE (provider, subject)
);

CREATE TABLE auth_sessions (
  id         uuid PRIMARY KEY,
  user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  token_hash bytea NOT NULL UNIQUE,    -- a leaked database does not leak logins
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz
);
CREATE INDEX auth_sessions_user ON auth_sessions (user_id);

CREATE TABLE consents (
  id             uuid PRIMARY KEY,
  user_id        uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  kind           text NOT NULL,        -- 'voice_processing', 'audio_retention'
  notice_version text NOT NULL,
  granted_at     timestamptz NOT NULL,
  withdrawn_at   timestamptz
);
CREATE INDEX consents_user ON consents (user_id, kind);

CREATE TABLE questions (
  id         uuid PRIMARY KEY,
  slug       text NOT NULL,
  version    int  NOT NULL,
  category   text NOT NULL,
  level      text NOT NULL,
  difficulty smallint NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
  prompt     text NOT NULL,
  guide      jsonb NOT NULL,           -- key points, common mistakes, follow-up ideas
  audio_key  text,                     -- stored speech, reused to save money
  active     boolean NOT NULL DEFAULT true,
  UNIQUE (slug, version)
);
CREATE INDEX questions_pick ON questions (category, level, difficulty) WHERE active;

CREATE TABLE interview_sessions (
  id               uuid PRIMARY KEY,
  user_id          uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  retry_of_turn_id uuid,               -- set when practising one question again
  category         text NOT NULL,
  level            text NOT NULL,
  difficulty       smallint NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
  duration_s       int NOT NULL CHECK (duration_s BETWEEN 60 AND 3600),
  status           text NOT NULL DEFAULT 'CREATED' CHECK (status IN
                   ('CREATED','READY','IN_PROGRESS','PAUSED','RECONNECTING',
                    'COMPLETED','CANCELLED','FAILED')),
  remaining_ms     int NOT NULL,
  plan             jsonb,
  prompt_version   text NOT NULL,
  connection_epoch int NOT NULL DEFAULT 0,
  created_at       timestamptz NOT NULL DEFAULT now(),
  started_at       timestamptz,
  ended_at         timestamptz,
  updated_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX sessions_history ON interview_sessions (user_id, created_at DESC, id DESC);
CREATE UNIQUE INDEX one_active_interview ON interview_sessions (user_id)
  WHERE status IN ('CREATED','READY','IN_PROGRESS','PAUSED','RECONNECTING');

CREATE TABLE interview_turns (
  id                uuid PRIMARY KEY,
  session_id        uuid NOT NULL REFERENCES interview_sessions ON DELETE CASCADE,
  seq               int  NOT NULL,
  kind              text NOT NULL CHECK (kind IN ('intro','question','follow_up','closing')),
  question_id       uuid REFERENCES questions,
  spoken_text       text NOT NULL,     -- what the AI said
  heard_text        text,              -- the part played, if interrupted
  answer_text       text,
  answer_corrected  text,              -- the user's fix of a wrong transcript
  answer_source     text CHECK (answer_source IN ('voice','typed')),
  client_answer_id  uuid,
  asked_at          timestamptz NOT NULL,
  answered_at       timestamptz,
  UNIQUE (session_id, seq),
  UNIQUE (session_id, client_answer_id)
);
ALTER TABLE interview_sessions
  ADD FOREIGN KEY (retry_of_turn_id) REFERENCES interview_turns ON DELETE SET NULL;

CREATE TABLE transcript_segments (
  turn_id    uuid NOT NULL REFERENCES interview_turns ON DELETE CASCADE,
  seq        int  NOT NULL,
  text       text NOT NULL,
  start_ms   int  NOT NULL,
  end_ms     int  NOT NULL CHECK (end_ms >= start_ms),
  confidence real,
  PRIMARY KEY (turn_id, seq)
);

CREATE TABLE reports (
  id             uuid PRIMARY KEY,
  session_id     uuid NOT NULL REFERENCES interview_sessions ON DELETE CASCADE,
  version        int  NOT NULL,
  status         text NOT NULL CHECK (status IN ('PENDING','GENERATING','READY','FAILED')),
  rubric_version text NOT NULL,
  model          text,
  overall_score  smallint CHECK (overall_score BETWEEN 0 AND 100),  -- NULL = not enough evidence
  body           jsonb,
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (session_id, version)
);

CREATE TABLE turn_evaluations (
  report_id uuid NOT NULL REFERENCES reports ON DELETE CASCADE,
  turn_id   uuid NOT NULL REFERENCES interview_turns ON DELETE CASCADE,
  dimension text NOT NULL,
  level     smallint CHECK (level BETWEEN 0 AND 4),                 -- NULL = not assessed
  evidence  text,
  reason    text NOT NULL,
  PRIMARY KEY (report_id, turn_id, dimension)
);
CREATE INDEX turn_evaluations_turn ON turn_evaluations (turn_id);

CREATE TABLE usage_events (
  id           uuid PRIMARY KEY,
  user_id      uuid REFERENCES users ON DELETE SET NULL,
  session_id   uuid REFERENCES interview_sessions ON DELETE SET NULL,
  provider     text NOT NULL,
  operation    text NOT NULL,          -- 'live_turn', 'report', 'stt', 'tts'
  model        text,
  units        jsonb NOT NULL,         -- tokens, seconds or characters
  cost_microusd bigint NOT NULL CHECK (cost_microusd >= 0),
  provider_request_id text,
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX usage_time ON usage_events (created_at);
CREATE INDEX usage_user_time ON usage_events (user_id, created_at);

CREATE TABLE jobs (
  id           uuid PRIMARY KEY,
  kind         text NOT NULL,
  dedupe_key   text NOT NULL UNIQUE,   -- 'report:<session>:<version>'
  payload      jsonb NOT NULL,
  status       text NOT NULL DEFAULT 'QUEUED'
               CHECK (status IN ('QUEUED','RUNNING','DONE','DEAD')),
  attempts     int NOT NULL DEFAULT 0,
  run_after    timestamptz NOT NULL DEFAULT now(),
  locked_until timestamptz
);
CREATE INDEX jobs_ready ON jobs (run_after) WHERE status IN ('QUEUED','RUNNING');

CREATE TABLE idempotency_keys (
  user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
  key        text NOT NULL,
  request_hash bytea NOT NULL,
  response   jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, key)
);

CREATE TABLE audit_events (
  id         uuid PRIMARY KEY,
  actor_id   uuid,                     -- no foreign key: must survive deletion
  action     text NOT NULL,
  target     text,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

## Why the important indexes exist

An **index** is like the one at the back of a book: faster to find things, but it must be updated on every write.

| Index | Question it answers quickly |
|---|---|
| `one_active_interview` | None: it is a *rule*. A second active interview cannot be inserted |
| `sessions_history` | "This user's latest 20 interviews" |
| `UNIQUE (session_id, seq)` | "All turns in order", and prevents two turn 5s |
| `UNIQUE (session_id, client_answer_id)` | Prevents saving one answer twice |
| `questions_pick` | "Active Python questions at this level" |
| `usage_time` | "How much have we spent today?" |
| `jobs_ready` | "What should the worker do next?" It stays small because finished jobs are not in it |

## Transactions

A **transaction** makes several changes succeed or fail together.

**Saving an answer.** The epoch check stops an old browser tab from writing:

```sql
BEGIN;
UPDATE interview_sessions
   SET remaining_ms = :remaining, updated_at = now()
 WHERE id = :session AND connection_epoch = :epoch AND status = 'IN_PROGRESS';
-- 0 rows changed: this connection is out of date, so roll back
UPDATE interview_turns
   SET answer_text = :text, client_answer_id = :answer_id,
       answer_source = 'voice', answered_at = now()
 WHERE session_id = :session AND seq = :seq AND answer_text IS NULL;
COMMIT;
```

**Finishing.** Setting `COMPLETED`, creating the `PENDING` report and inserting the job happen in one transaction. With a separate queue such as Redis, a crash between the two steps would lose the report.

**Never call Claude inside a transaction.** It would hold a database connection for seconds and exhaust the pool.

**Worker taking a job:**

```sql
UPDATE jobs SET status = 'RUNNING', attempts = attempts + 1,
                locked_until = now() + interval '5 minutes'
 WHERE id = (SELECT id FROM jobs
              WHERE (status = 'QUEUED' AND run_after <= now())
                 OR (status = 'RUNNING' AND locked_until < now())
              ORDER BY run_after
              FOR UPDATE SKIP LOCKED LIMIT 1)
RETURNING *;
```

`SKIP LOCKED` lets two workers each take a different job without waiting. If a worker dies, the lock expires and another retries.

## Example queries

```sql
-- History page. This "keyset" paging stays fast on page 500; OFFSET reads and discards rows.
SELECT id, category, status, created_at FROM interview_sessions
 WHERE user_id = :me AND (created_at, id) < (:last_created_at, :last_id)
 ORDER BY created_at DESC, id DESC LIMIT 20;

-- Progress by skill
SELECT e.dimension, date_trunc('week', r.created_at) AS week, avg(e.level) AS level
  FROM turn_evaluations e
  JOIN reports r ON r.id = e.report_id AND r.status = 'READY'
  JOIN interview_sessions s ON s.id = r.session_id
 WHERE s.user_id = :me GROUP BY 1, 2 ORDER BY 2;

-- Spend today, for the budget guard
SELECT coalesce(sum(cost_microusd), 0) FROM usage_events
 WHERE created_at >= date_trunc('day', now());
```

**An optimisation example.** `WHERE date(created_at) = current_date` cannot use `usage_time`, because the index stores `created_at`, not `date(created_at)`. Written as `created_at >= date_trunc('day', now())`, it can. Prove it with `EXPLAIN (ANALYZE, BUFFERS)`.

## Normalisation

*Normalising* means storing each fact once. We break the rule on purpose in one place: `spoken_text` copies the question's words into the turn, because history must show what was *actually said*, even after the question is edited.

User progress is **calculated**, not stored. At 180 MB of growth a month there is no need for a summary table that could drift out of date.

## Deletion and retention

| Data | Kept |
|---|---|
| Raw audio | Never stored |
| Transcripts and reports | Until the user deletes them; the user can choose automatic deletion after 90 days |
| Uploaded documents | 30 days after last use |
| Expired sign-in sessions, idempotency keys | 7 days, 24 hours |
| Usage events | 24 months, with the user link removed on deletion |
| Audit events | 12 months, containing no transcript text |
| Backups | Provider window; 7 days planned |

**Deleting an account:** mark `deleted_at` and end all sessions immediately, then a job permanently removes the data within 7 days. Backups expire after that. The privacy notice must say so.

## Migrations and backups

**Migrations:** use *expand, migrate, contract*. To rename a column: add the new one, write to both, copy old data, switch reads, and remove the old one in a later release. The old and new versions of the app run together during a deploy, so both must work.

**Backups:** managed point-in-time recovery, plus a weekly export to separate storage. **Practise a restore every three months.** An untested backup is only a hope.
