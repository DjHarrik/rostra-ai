-- Learning exercise. Only run through check.py in its disposable database.
-- The runner inserts the four SQL blocks from database-design.md where marked.
SET TIME ZONE 'UTC';
@schema@

SELECT count(*) = 15 AS schema_ok
FROM pg_tables WHERE schemaname = 'public';

INSERT INTO users (id, email, display_name)
VALUES ('00000000-0000-0000-0000-000000000001', 'a@example.invalid', 'A'),
       ('00000000-0000-0000-0000-000000000002', 'b@example.invalid', 'B');
INSERT INTO interview_sessions
  (id,user_id,category,level,difficulty,duration_s,status,remaining_ms,prompt_version,connection_epoch)
SELECT uuidv7(),id,'python','junior',2,600,'IN_PROGRESS',600000,'test',2 FROM users;
INSERT INTO interview_turns (id,session_id,seq,kind,spoken_text,asked_at)
SELECT uuidv7(),s.id,1,'question','Explain an index.',now() FROM interview_sessions s;

-- A second active interview must fail even if a caller forgets to check.
DO $case$
BEGIN
  INSERT INTO interview_sessions
    (id,user_id,category,level,difficulty,duration_s,status,remaining_ms,prompt_version)
  SELECT uuidv7(),user_id,category,level,difficulty,duration_s,status,remaining_ms,prompt_version
  FROM interview_sessions WHERE user_id = :me;
  RAISE EXCEPTION 'Second active interview was accepted';
EXCEPTION WHEN unique_violation THEN
  IF SQLERRM NOT LIKE '%one_active_interview%' THEN RAISE; END IF;
END
$case$;

-- First run the example with a current tab.
@current_answer@
SELECT (t.answer_text = 'A valid answer' AND s.remaining_ms = 550000) AS current_ok
FROM interview_turns t JOIN interview_sessions s ON s.id=t.session_id WHERE s.user_id = :me AND t.seq=1;

-- Same answer, now with a different clock value. The second UPDATE changes zero rows.
@repeat_answer@
SELECT remaining_ms = 550000 AS retry_leaves_clock_alone
FROM interview_sessions WHERE user_id = :me;

-- A stale tab submits an answer to an unanswered turn.
INSERT INTO interview_turns (id,session_id,seq,kind,spoken_text,asked_at)
SELECT uuidv7(),id,2,'question','What is a transaction?',now()
FROM interview_sessions WHERE user_id = :me;
@stale_answer@
SELECT answer_text IS NULL AS stale_tab_rejected
FROM interview_turns WHERE session_id = :session AND seq=2;

-- Both references exist, but the turn belongs to a different interview.
INSERT INTO reports (id,session_id,version,status,rubric_version)
VALUES (uuidv7(),:session,1,'READY','test');
INSERT INTO turn_evaluations (report_id,turn_id,dimension,level,reason)
SELECT r.id,t.id,'technical_accuracy',3,'Fixture only'
FROM reports r CROSS JOIN interview_turns t WHERE t.session_id <> r.session_id;
SELECT NOT EXISTS (
  SELECT 1 FROM turn_evaluations e JOIN reports r ON e.report_id=r.id
  JOIN interview_turns t ON e.turn_id=t.id WHERE r.session_id <> t.session_id
) AS evaluations_stay_together;

INSERT INTO jobs (id, kind, dedupe_key, payload) VALUES (uuidv7(),'report','test','{}');
@claim@
@claim@
SELECT status='RUNNING' AND attempts=1 AND locked_until>now() AS claim_ok FROM jobs;
UPDATE jobs SET locked_until=now()-interval '1 second';
@claim@
SELECT attempts=2 AS reclaim_ok FROM jobs;

@queries@
SELECT 'done' AS completed;
