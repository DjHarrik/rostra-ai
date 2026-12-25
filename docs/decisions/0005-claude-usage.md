# 0005: How we use Claude

**Status:** Proposed, 22 December 2026

**Decision**

1. One Claude call per live turn, streamed as text with a one-line control header.
2. Haiku 5.5 for live turns; Sonnet 5.6 for personalised plans and reports; Opus 5.6 as the quality yardstick.
3. No scoring during the interview.
4. Code owns time, allowed moves and score totals.

**Why.** The plan already holds key points and follow-up ideas, so the live model has a clear, small job where speed matters most. The report is where users judge our quality. Cost per interview: Haiku only ₹1, this mix ₹13, Opus everywhere ₹38.

**Alternatives.** Separate agents for planning, asking, timing and judging: more delay, cost and ways to fail. A speech-to-speech model from another company: natural, but it changes the requirement that Claude is the interviewer, and gives less control over the text we score.

**Downsides.** Haiku may ask shallower follow-ups. This is a guess until tested.

**Change our mind if** in the Phase 4 comparison reviewers clearly prefer Sonnet's follow-ups and its delay fits the budget, or if the report benchmark shows Haiku is good enough or only Opus is.
