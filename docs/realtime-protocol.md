# Realtime protocol (Phase 6)

**Status: planned.** One WebSocket per live interview: `wss://<api>/v1/realtime`.

## Connecting

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  B->>A: POST /interviews/{id}/connection-tickets (cookie)
  A-->>B: ticket, valid 30 s, single use
  B->>A: open WebSocket
  A->>A: check Origin
  B->>A: session.join with ticket and last_seq
  A->>A: use ticket, connection_epoch + 1
  A-->>B: session.snapshot
```

The ticket travels in the first message, not the address, because addresses end up in logs. A connection that does not join within 5 seconds is closed.

## Messages

JSON for events, binary for audio.

```json
{
  "v": 1,
  "type": "caption.final",
  "seq": 87,
  "ts": "2026-12-22T10:15:30.120Z",
  "data": { "turn_seq": 5, "text": "An index is a separate data structure" }
}
```

`seq` starts at 1 and rises by 1, separately in each direction.

### Browser to server

| Type | Data | Notes |
|---|---|---|
| `session.join` | `ticket`, `last_seq` | Must be first |
| `turn.finish` | `client_answer_id`, `turn_seq` | "I'm done" button |
| `turn.text` | `client_answer_id`, `turn_seq`, `text` | Typed answer |
| `speech.interrupted` | `utterance_id`, `played_ms` | Browser heard the user and stopped playback |
| `playback.progress` | `utterance_id`, `played_ms`, `finished` | Tells us what was heard |
| `mic.muted` | `muted` | |
| `control.pause`, `control.resume`, `control.end` | | |
| `ping` | | Every 15 s |

### Server to browser

| Type | Data | Notes |
|---|---|---|
| `session.snapshot` | lifecycle, phase, `remaining_ms`, turns, current question | Everything needed to redraw the screen |
| `state.changed` | lifecycle, phase | |
| `caption.partial` | `turn_seq`, `text` | Replaces the previous partial |
| `caption.final` | `turn_seq`, `text` | |
| `speech.started` | `utterance_id`, `text`, `format` | |
| `speech.ended` | `utterance_id` | All audio sent |
| `speech.cancelled` | `utterance_id` | Throw away remaining audio |
| `timer.sync` | `remaining_ms` | Every 10 s and at each state change |
| `provider.degraded` | `capability`, `fallback` | For example, voice output is now text |
| `interview.ended` | `reason`, `report_id` | |
| `error` | `code`, `message`, `retryable` | |
| `pong` | | |

### Audio frames

| Direction | Format | Header before the audio |
|---|---|---|
| Browser to server | 16 kHz, 16-bit, mono PCM, 80 ms = 2,560 bytes | 4 bytes: chunk number |
| Server to browser | MP3 or PCM, announced in `speech.started` | 4 bytes utterance number, 4 bytes chunk number |

The utterance number lets the browser drop audio that arrives after a cancel. The 80 ms size follows [Deepgram Flux's recommendation](https://developers.deepgram.com/docs/flux/quickstart). PCM first because it is simple; compress with Opus later if bandwidth matters.

## Ordering, duplicates and gaps

- WebSocket keeps order *within* a connection. Trouble happens *between* connections.
- **Duplicate answer:** the database rejects a repeated `client_answer_id`, and the server replies with the saved result.
- **Out-of-date event:** an event for an old `turn_seq` or `utterance_id` is ignored and counted.
- **Gap after reconnecting:** we do not replay old events. `session.snapshot` gives the present truth, which is simpler and always correct.

## Reconnecting

1. Socket closes, or no `pong` for 20 seconds.
2. The browser stops playback, shows "Reconnecting...", and waits 0.5, 1, 2, 4, then 8 seconds, each with some randomness.
3. It gets a new ticket and joins. The server raises `connection_epoch`; the old connection can no longer write.
4. If the AI was speaking, it repeats the question. If the user was speaking, their finished phrases are restored and they are asked to continue.
5. After 5 minutes the interview ends and is saved.

A second tab uses the same mechanism: the newest wins, and the older is told `replaced_by_new_connection`.

## Backpressure

**Backpressure** is what to do when data arrives faster than it can be handled.

| Place | Limit | Then |
|---|---|---|
| Mic audio waiting for speech-to-text | 5 s | Drop the oldest, warn the user |
| Audio waiting for a slow browser | 10 s | Pause text-to-speech |
| Message size | 64 KB | Close with 1009 |
| Mic data rate | 1.5 × expected | Close with 1008; it is not a real microphone |

Every queue has a limit. An unlimited queue turns a slow user into a crashed server.

## Close codes

| Code | Meaning | Browser should |
|---|---|---|
| 1000 | Finished | Go to the report |
| 1012 | Server restarting | Reconnect |
| 1008, 4401 | Not allowed; bad ticket | Get one new ticket, then show an error |
| 4409 | Replaced by a newer connection | Stop |
| 4429 | Quota or budget reached | Explain, stop |
