# 0003: Browser speech first, then our own WebSocket

**Status:** Proposed, 22 December 2026

**Decision.** Phase 4 uses the browser's speech features with HTTP streaming. Phase 6 uses one WebSocket through our server. WebRTC only if measurements demand it.

| | WebSocket through our server | Browser straight to speech provider | WebRTC with LiveKit |
|---|---|---|---|
| Control and safety | Full | Browser could tamper with results | Full |
| Poor networks | Weak | Weak | Strong |
| Running cost | Small bandwidth cost | Lowest | Hosted agents [$0.01/min](https://livekit.com/pricing), about $600 a month at 60,000 minutes; self-run agents cost less but need more work |
| Complexity | Medium | Low | High |

**Why.** Our server must own the timer, the transcript and the spending. WebSocket is enough to learn and to launch.

**Downsides.** One lost packet delays everything behind it. We write interruption handling ourselves.

**Change our mind if** more than 5% of sessions have audio gaps caused by the network, or mobile becomes the main use.
