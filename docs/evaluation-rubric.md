# Evaluation rubric, version 1 (draft)

**Principle:** the model observes, code calculates. Asked for "a score out of 100", a model gives a different number each time. Choosing between five written descriptions is much steadier.

## Weights

| Dimension | Technical | Behavioural |
|---|---|---|
| Technical accuracy | 25 | not used |
| Problem solving | 15 | 15 |
| Technical depth | 15 | not used |
| Completeness | 10 | 15 |
| Trade-off reasoning | 10 | 10 |
| Answer structure | 10 | 20 |
| Communication clarity | 10 | 15 |
| Relevant examples | 5 | 25 |
| **Total** | **100** | **100** |

Behavioural answers are about real experience, so examples and structure matter most.

## Levels

| Level | General meaning | Technical accuracy | Trade-off reasoning |
|---|---|---|---|
| 0 | Wrong or absent when asked | Main claim is wrong | Asked, but offers none |
| 1 | Weak | Some truth, with a serious error | Says "it depends" only |
| 2 | Partial | Mostly right, with a gap or small error | One pro or con |
| 3 | Solid | Right, with no important error | Compares two options for this situation |
| 4 | Excellent | Right and precise, including edge cases | Compares, chooses, and says when they would change |
| null | Not assessed | The question did not test it | Not relevant |

Every dimension gets its own column like these before launch. Levels are judged **against the chosen experience level**: a 4 for a fresher is not a 4 for a senior.

## Calculation

```text
dimension average = average of its non-null levels across answers
overall = 100 × Σ(weight × average ÷ 4) ÷ Σ(weights of assessed dimensions)
```

**Example.** Accuracy 3.0 (25), problem solving 2.5 (15), depth 2.0 (15), completeness 2.0 (10), trade-offs not assessed, structure 3.0 (10), clarity 3.0 (10), examples 2.0 (5).

```text
earned   = 18.75 + 9.375 + 7.5 + 5 + 7.5 + 7.5 + 2.5 = 58.125
possible = 25 + 15 + 15 + 10 + 10 + 10 + 5           = 90
overall  = 100 × 58.125 ÷ 90 = 64.6, shown as 65
```

**No overall score** is shown if assessed weights total under 60, or fewer than 3 questions were answered. The report says "not enough evidence" and still gives feedback.

## Evidence check

For each quote, code ignores capital letters, punctuation and extra spaces, then looks for it in that answer.

- Found: keep it, and link it to that moment in the transcript.
- Not found: remove the criticism and set the level to null.
- More than 20% not found: generate the report again once; if it happens again, mark it failed.

This proves the quote is real. It does not prove the *judgement* is right. That is what the benchmark is for.

## Fairness rules

- Never score or mention accent, pronunciation, tone, emotion, personality, intelligence or employability.
- Clarity means "can the ideas be followed?", not grammar or fluency.
- When a transcript looks garbled, mark the answer uncertain. The user can correct it and request a new report.
- **Speaking pace** (words ÷ minutes of actual speech) and filler words are shown as information only. They are hidden when timestamps are missing or confidence is low. Many speech services remove "um", so check before counting.

## Benchmark

30 written answers: 3 topics × weak, partial, strong, plus tricky ones such as confident but wrong, correct but informal, and prompt injection. Two people with relevant experience score each one first.

| Check | Target |
|---|---|
| Same answer scored 5 times: standard deviation | at most 5 points |
| Difference from the human average | within 10 points for 85% |
| Strong ranks above partial above weak | 95% |
| Same content, polished versus informal wording: accuracy score | within 5 points |
| Quotes verified | 98% |

Run it when the prompt, rubric or model changes. Changing the rubric makes scores incomparable, so progress charts mark where the version changed.

**This benchmark also decides whether the report uses Haiku, Sonnet or Opus:** pick the cheapest that passes.

Until it passes, the product shows the score as "beta".
