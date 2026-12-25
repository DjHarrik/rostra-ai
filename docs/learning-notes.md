# Learning notes: Phase 0 and 1

## Revision in one minute

- Claude reads and writes text only. We add ears (speech-to-text) and a mouth (text-to-speech).
- Speed comes from **overlap**: speak the first sentence while the rest is being written.
- Servers care about **concurrent** users. Little's Law: people inside = arrival rate × time each stays.
- **Code decides, the model suggests.**
- A **state machine** makes impossible situations impossible.
- The **database** enforces rules that must survive two requests at the same moment.
- Speech and reports cost most. The live conversation is almost free with Haiku.
- The biggest risks are quality of conversation and price, not server load.

## Three ideas in depth

### WebSocket

1. **What is it?** A connection that stays open so both sides can send at any time.
2. **Why do we need it?** Audio flows up while captions and speech flow down, together.
3. **What problem does it solve?** With plain HTTP the server cannot speak first.
4. **How does it work inside?** It starts as an HTTP request asking to "upgrade". The server answers 101, and the same TCP connection then carries small framed messages.
5. **Without it?** The browser asks "anything new?" many times a second: slow and wasteful.
6. **Alternatives?** Server-Sent Events (one direction), WebRTC (best for media).
7. **Why this one?** The simplest thing that carries audio both ways.
8. **Disadvantages?** Each user holds a connection; deploys break them; TCP stalls on lost packets.
9. **How can it fail?** Silent disconnects, so we ping. Slow readers, so every queue has a limit.
10. **How do we test it?** Cut the connection mid-answer, send duplicates, open two tabs.
11. **How does it scale?** Add servers. Any server can load the session from the database.
12. **In an interview:** "I used WebSockets because traffic is bidirectional and continuous. I kept durable state in Postgres, so connections are disposable."

### State machine

1. **What is it?** A list of situations and the allowed moves between them.
2. **Why do we need it?** Pause, timer, disconnect and speech can all happen at once.
3. **What problem does it solve?** Contradictory flags such as speaking and paused.
4. **How does it work inside?** One function receives (state, event) and returns the next state and actions, or refuses.
5. **Without it?** Bugs that appear only when two things happen in a certain order.
6. **Alternatives?** Several true/false flags, or a workflow engine.
7. **Why this one?** It is a small pure function: no network, no database, easy to test.
8. **Disadvantages?** Adding a state means thinking about every event. That is also its benefit.
9. **How can it fail?** Late events. We compare utterance and connection numbers.
10. **How do we test it?** Every state with every event, plus random event sequences.
11. **How does it scale?** One per interview, so interviews never affect each other.
12. **In an interview:** "I separated lifecycle, turn phase and report status, because they change independently."

### Prompt caching

1. **What is it?** Claude remembers the processed beginning of a prompt for a few minutes.
2. **Why do we need it?** Each turn resends the same rules and plan.
3. **What problem does it solve?** Paying full price and waiting for repeated text.
4. **How does it work inside?** It matches from the first character. Any change breaks the match from there on.
5. **Without it?** Correct answers, but slower and dearer.
6. **Alternatives?** Shorter prompts, or summarising history.
7. **Why this one?** Large saving for little work: Haiku cached input costs a tenth.
8. **Disadvantages?** The first write costs 25% extra; it expires after 5 idle minutes.
9. **How can it fail?** Quietly. Putting the current time at the top breaks it every turn.
10. **How do we test it?** Check that `cache_read_input_tokens` is above zero from turn 2.
11. **How does it scale?** Cached reads do not count toward the input limit on current models.
12. **In an interview:** "I put stable content first and changing content last, and I monitored the cache hit rate."

## Questions

Try each before opening the hint. Send me your answers and I will evaluate them.

**Easy**

1. What is the difference between registered, daily active and concurrent users?
2. Why can the browser never hold the Claude key?
3. What do STT, TTS and VAD mean?

**Medium**

4. Why does streaming make the AI feel faster even if the total time is unchanged?
5. When would you choose SSE over WebSocket?
6. Why do we calculate the total score in code?

**Hard**

7. A user double-clicks "Create interview". Name every layer that protects us.
8. Why do we save "what was heard" as well as "what was said"?
9. Why is calling Claude inside a database transaction dangerous?

<details><summary>Hints</summary>

4: Which moment does the user notice? 5: Who needs to talk? 7: Button, idempotency key, partial index. 8: What will the AI assume next? 9: How many connections are in the pool, and how long is each held?
</details>

**Advanced**

10. Peak is 200 concurrent and each server safely handles 40. How many servers do you run, and why not exactly 5?
11. Design the test proving that user A cannot read user B's report.

**Deep**

12. Two servers both think they own an interview. Follow `connection_epoch` step by step. What does each database write do?
13. Eager end-of-turn detection starts Claude early and sometimes wastes the call. Write the formula for when it is worth it.

**Ultra-deep**

14. TCP loses one 80 ms audio packet with a 200 ms round trip. What does the listener hear over WebSocket, and over WebRTC? How does buffer size change it?
15. Your report model is replaced by a newer one and average scores rise 6 points. Did users improve? Design the investigation and what users see.

<details><summary>Hints</summary>

10: One server is always being deployed or failing. 12: Which `UPDATE` changes 0 rows? 13: Compare probability × time saved with probability × cost wasted. 14: Who waits, and who guesses? 15: What stays fixed while the model changes?
</details>

## Coding exercise

Write a pure Python function `next_state(state, event)` for the lifecycle in section 21 of the system design. Refuse invalid moves with a clear error. Then write a test that tries **every** state with **every** event. No frameworks.

Next step: add `answers_saved` so that a timeout chooses COMPLETED or CANCELLED correctly.

## Debugging exercise

This quota check passes every test, yet some users get two free interviews. Find the cause, and give two fixes.

```python
async def create_interview(user_id):
    used = await count_interviews(user_id)
    if used >= 1:
        raise QuotaExceeded()
    await insert_interview(user_id)
```

<details><summary>Hint</summary>

Run two copies side by side, line by line. What does each read before either writes?
</details>

## System design interview question

*Design a live captioning service for online classes: 500 classes at once, each with 1 speaker and 40 viewers. Captions must appear within 2 seconds.*

Take 35 minutes: requirements (5), estimates (5), overall design (10), deep dive (10), failures (5). Compare with our design: what changes when one person speaks and forty listen?
