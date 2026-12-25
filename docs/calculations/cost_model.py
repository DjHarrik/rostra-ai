"""Capacity and cost model. Standard library only.  Run: python docs/calculations/cost_model.py

Every input is an ASSUMPTION or a PRICE (checked 22 Dec 2026, sources in docs/cost-estimation.md).
Change an input, rerun, and copy the new results into the docs.
"""
INR = 92.31                     # INR per USD, 18 Dec 2026, derived from ECB euro reference rates

# --- interview shape (assumptions) ---
MINUTES, TURNS = 20, 12
WORDS_PER_ANSWER, WORDS_PER_QUESTION, INTRO_OUTRO_WORDS = 130, 45, 150
CHARS_PER_WORD, TOKENS_PER_WORD = 6, 1.8      # 1M tokens is about 555k words (Claude docs)
AI_WPM, USER_WPM = 150, 130

# --- Claude USD per million tokens: input, 5-min cache write, cache read, output ---
CLAUDE = {"haiku-5-5": (.10, .125, .01, .50), "sonnet-5-6": (2, 2.5, .10, 10), "opus-5-6": (4, 5, .20, 20)}
STATIC_PROMPT = 3500                          # system prompt + interview plan
LIVE_OUT = 350                                # spoken text + control line + low-effort thinking
PLAN_IN, PLAN_OUT = 3000, 2500                # output includes thinking
REPORT_IN_FIXED, REPORT_OUT = 5500, 9000      # instructions + rubric + plan; output includes thinking

# --- speech ---
STT = {"Deepgram Nova-3 (promo)": .0048, "Deepgram Nova-3 (list)": .0077, "Deepgram Flux EN (promo)": .0065,
       "Deepgram Flux EN (list)": .0077, "ElevenLabs Scribe realtime": .22 / 60, "Azure real-time (Central India)": 1 / 60}
TTS = {"Google WaveNet": 4, "Azure Neural (Central India)": 15, "Google Neural2": 16, "Google Chirp 3 HD / Deepgram Aura-2": 30, "ElevenLabs Flash": 40}

# --- fixed monthly USD (Render prices; starred items are placeholders, not verified) ---
MVP_FIXED = {"web 512MB": 7, "api 512MB": 7, "postgres 256MB": 6, "domain*": 1}
PROD_FIXED = {"Render Pro workspace": 25, "api 2 x 1CPU/2GB": 50, "web": 7, "worker": 7, "postgres 1CPU/2GB": 40,
              "bandwidth": 14, "error tracking and uptime*": 26, "domain, email, storage*": 5}

answer_tok, question_tok = WORDS_PER_ANSWER * TOKENS_PER_WORD, WORDS_PER_QUESTION * TOKENS_PER_WORD
turn_tok = answer_tok + question_tok
ai_words = TURNS * WORDS_PER_QUESTION + INTRO_OUTRO_WORDS
tts_chars = ai_words * CHARS_PER_WORD
transcript_tok = TURNS * turn_tok


def live(model):
    """12 calls. Call 1 writes the static prompt to cache; later calls read it and write only the new turn."""
    _, write, read, out = CLAUDE[model]
    cost, cached = 0.0, 0.0
    for turn in range(TURNS):
        new = STATIC_PROMPT + answer_tok if turn == 0 else turn_tok
        cost += cached * read + new * write + LIVE_OUT * out
        cached += new
    return cost / 1e6


def once(model, tokens_in, tokens_out):
    inp, _, _, out = CLAUDE[model]
    return (tokens_in * inp + tokens_out * out) / 1e6


def claude(live_model, deep_model):
    return (live(live_model) + once(deep_model, PLAN_IN, PLAN_OUT)
            + once(deep_model, REPORT_IN_FIXED + transcript_tok, REPORT_OUT))


def money(usd):
    return f"${usd:,.3f} / Rs {usd * INR:,.1f}" if usd < 10 else f"${usd:,.0f} / Rs {usd * INR:,.0f}"


def main():
    print("== Interview shape ==")
    print(f"AI speaks {ai_words / AI_WPM:.1f} min ({tts_chars:,} chars); user speaks "
          f"{TURNS * WORDS_PER_ANSWER / USER_WPM:.1f} min; transcript {transcript_tok:,.0f} tokens")
    total_in = sum(STATIC_PROMPT + answer_tok + t * turn_tok for t in range(TURNS))
    print(f"Live-call input {total_in:,.0f} tokens (mostly cached), live output {TURNS * LIVE_OUT:,}; "
          f"plan {PLAN_IN:,}/{PLAN_OUT:,}; report {REPORT_IN_FIXED + transcript_tok:,.0f}/{REPORT_OUT:,}")

    print("\n== Claude cost per interview (live model + plan/report model) ==")
    for m in CLAUDE:
        print(f"  live only {m:11} {money(live(m))} | plan {money(once(m, PLAN_IN, PLAN_OUT))} | "
              f"report {money(once(m, REPORT_IN_FIXED + transcript_tok, REPORT_OUT))}")
    mixes = {"E Haiku everywhere": claude("haiku-5-5", "haiku-5-5"),
             "A Haiku live + Sonnet deep": claude("haiku-5-5", "sonnet-5-6"),
             "B Haiku live + Opus deep": claude("haiku-5-5", "opus-5-6"),
             "C Sonnet live + Opus deep": claude("sonnet-5-6", "opus-5-6"),
             "D Opus everywhere": claude("opus-5-6", "opus-5-6")}
    for k, v in mixes.items():
        print(f"  {k:28} {money(v)}")

    print("\n== Speech cost per interview ==")
    for k, v in STT.items():
        print(f"  STT {k:38} {money(v * MINUTES)}")
    for k, v in TTS.items():
        print(f"  TTS {k:38} {money(v * tts_chars / 1e6)}")

    print("\n== Monthly plans ==")
    stt_promo, stt_list = STT["Deepgram Flux EN (promo)"], STT["Deepgram Flux EN (list)"]
    a, b = mixes["A Haiku live + Sonnet deep"], mixes["B Haiku live + Opus deep"]
    mvp_fixed = sum(MVP_FIXED.values())
    prod_fixed = sum(PROD_FIXED.values())
    plans = [("1 Local prototype, Haiku everywhere, 30 interviews", 30, mixes["E Haiku everywhere"], 0, 0, 0),
             ("1 Local prototype, 30 interviews", 30, a, 0, 0, 0),
             ("2 MVP, 300 interviews", 300, a, stt_promo, 16, mvp_fixed),
             ("3 1,000 users, 3,000 interviews (promo STT)", 3000, a, stt_promo, 16, prod_fixed),
             ("3 same, list STT price", 3000, a, stt_list, 16, prod_fixed),
             ("3 same, list STT, Opus deep, HD voice", 3000, b, stt_list, 30, prod_fixed)]
    for name, n, c, stt, tts, fixed in plans:
        free = 1_000_000 if tts else 0        # Google Neural2 and Chirp 3 HD: 1M free characters a month
        claude_m, stt_m = n * c, n * MINUTES * stt
        tts_m = max(0, n * tts_chars - free) * tts / 1e6
        total = claude_m + stt_m + tts_m + fixed
        print(f"  {name}\n    Claude {money(claude_m)} | STT {money(stt_m)} | TTS {money(tts_m)} | fixed {money(fixed)}"
              f"\n    TOTAL {money(total)} | per interview {money(total / n)}")

    print("\n== Savings levers per interview ==")
    print(f"  Stop paying for STT while the AI speaks: {money(ai_words / AI_WPM * stt_promo)}")
    print(f"  Reuse stored audio for half of the AI speech: {money(tts_chars / 2 * 16 / 1e6)}")
    print("\n== Capacity ==")
    day = 100
    print(f"  Average concurrency over a 12 h active day: {day * MINUTES / (12 * 60):.1f}; design peak 20")
    for c in (20, 100, 1000):
        turns_min = c * TURNS / MINUTES
        pcm = c * 256 / 1000
        print(f"  {c:>5} concurrent: {turns_min:,.0f} Claude turns/min, uncached input {turns_min * turn_tok:,.0f} tok/min, "
              f"output {turns_min * LIVE_OUT:,.0f} tok/min, mic audio in {pcm:,.1f} Mbit/s and out to STT {pcm:,.1f} Mbit/s, "
              f"DB writes {turns_min * 4 / 60:,.1f}/s, session RAM {c * 5:,} MB")
    pcm_mb = 256_000 / 8 * 60 * MINUTES / 1e6
    print(f"  Mic PCM per interview {pcm_mb:.1f} MB; relayed out {pcm_mb * 3000 / 1000:.0f} GB/month at 3,000 interviews "
          f"= {money(max(0, pcm_mb * 3 - 25) * .15)} at $0.15/GB after 25 GB")
    print(f"  DB growth at 60 KB per interview: {60 * 3000 / 1000:.0f} MB/month, {60 * 3000 * 12 / 1e6:.1f} GB/year")
    print(f"  Speech minutes per month: {3000 * MINUTES:,}")
    print("\n== Registered users, same usage ratio (3 interviews per user per month; peak = 2% of users) ==")
    for users in (1_000, 10_000, 100_000, 1_000_000):
        n = users * 3
        var = a + MINUTES * stt_list + tts_chars * 16 / 1e6
        print(f"  {users:>9,}: {n:>9,} interviews/month, peak {users // 50:>6,} concurrent, variable cost {money(n * var)}")


main()
