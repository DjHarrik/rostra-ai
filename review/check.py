"""Run the design review locally. No account, API or existing database needed."""
import argparse
import asyncio
import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOCS = ROOT / "docs"
PG = Path("C:/Program Files/PostgreSQL/18/bin")
FINDINGS = []


def require(condition, description):
    if not condition:
        raise RuntimeError(description)


def result(ok, label):
    if not ok:
        FINDINGS.append(label)
    print(("PASS   " if ok else "REVIEW ") + label)


def read(path):
    return path.read_text(encoding="utf-8")


def blocks(source, language):
    return re.findall(r"^```" + language + r"\n(.*?)\n```", source, re.S | re.M)


def reviewed(text, digest, name):
    # Run only the reviewed versions of the examples.
    require(hashlib.sha256(text.encode()).hexdigest() == digest,
            f"{name} changed since the review. Inspect the new code before rerunning it.")


def check_documents():
    files = [*ROOT.glob("*.md"), *DOCS.glob("*.md"), *(DOCS / "decisions").glob("*.md"),
             *HERE.glob("*.md")]
    links = examples = diagrams = 0
    for path in files:
        content = read(path)
        for example in blocks(content, "json"):
            json.loads(example)
            examples += 1
        diagrams += len(blocks(content, "mermaid"))
        for dest in re.findall(r"\]\(([^)]+)\)", content):
            if dest.startswith(("https://", "http://", "mailto:")):
                continue
            filename, _, section = dest.partition("#")
            target = (path.parent / filename).resolve() if filename else path
            require(target.is_relative_to(ROOT) and target.exists(), f"{path.name}: missing {dest}")
            if section:
                headings = re.findall(r"^#+ (.*)$", read(target), re.M)
                slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                require(section in slugs, f"{path.name}: missing heading {dest}")
            links += 1
    require(examples and links, "No examples or links found")
    print(f"PASS   {links} local Markdown links and {examples} JSON examples in {len(files)} files")
    print(f"INFO   {diagrams} Mermaid blocks counted only. No rendering or remote link test.")
    rubric = read(DOCS / "evaluation-rubric.md")
    weights = re.findall(r"^\| [^|]+ \| (\d+) \| (\d+|not used) \|$", rubric, re.M)
    tech = [int(t) for t, _ in weights]
    behaviour = [int(b) for _, b in weights if b.isdigit()]
    require(len(tech) == 8 and sum(tech) == sum(behaviour) == 100, "Check rubric weights")
    levels = [3, 2.5, 2, 2, None, 3, 3, 2]
    assessed = [(w, v) for w, v in zip(tech, levels) if v is not None]
    score = 25 * sum(w * v for w, v in assessed) / sum(w for w, v in assessed)
    require(round(score) == 65, "Check worked score")
    print(f"PASS   Both sets of weights total 100. Worked score {score:.2f} rounds to 65.")


def check_money():
    path = DOCS / "calculations" / "cost_model.py"
    reviewed(read(path), "12726860c0eeae1e41bb0980abfa9400436b77703d5b4a1616c3065b10d42ebc", "Calculator")
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        model = runpy.run_path(str(path), run_name="__main__")
    # Independently compute total input, writes and reads with the draft assumptions.
    inputs = [3500 + 234 + i * 315 for i in range(12)]
    written = inputs[-1]
    reads = sum(inputs) - written
    live = (written * .125 + reads * .01 + 4200 * .50) / 1_000_000
    mix = live + ((3000 + 9280) * 2 + (2500 + 9000) * 10) / 1_000_000
    cheap = live + ((3000 + 9280) * .1 + (2500 + 9000) * .5) / 1_000_000
    require(math.isclose(model["claude"]("haiku-5-5", "sonnet-5-6"), mix), "Check model mix")
    monthly = [30 * cheap, 30 * mix, 300 * mix + 39 + 3.872 + 21,
               3000 * mix + 390 + 182.72 + 174, 3000 * mix + 462 + 182.72 + 174]
    totals = re.findall(r"TOTAL \$([\d.,]+)", output.getvalue())
    require(len(totals) == 6, "Monthly totals are missing")
    for value, printed in zip(monthly, totals):
        expected = f"{value:,.3f}" if value < 10 else f"{value:,.0f}"
        require(expected == printed, f"Expected {expected}, saw {printed}")
    print(f"PASS   Calculator ran. Monthly USD: local {monthly[0]:.3f}, MVP {monthly[2]:.2f}, large {monthly[4]:.2f}.")
    print("INFO   These estimates use the file's assumptions. No provider was called.")
    advertised = re.search(r"20 concurrent: .*?uncached input ([\d,]+) tok/min", output.getvalue())
    require(advertised, "Missing capacity output")
    result(written == int(advertised[1].replace(",", "")),
           f"At one start/min including first prompts: {written:,} new live tokens/min. Calculator: {advertised[1]}.")


async def check_exercise():
    code, = blocks(read(DOCS / "learning-notes.md"), "python")
    reviewed(code, "50925935a749a11a4fa22c9c1fa6dafc2ca68655941be20d4b3a04509fbed526", "Exercise")
    rows = []

    async def count_interviews(user_id):
        snapshot = rows.count(user_id)
        await asyncio.sleep(0)  # allow the other request to read the same count
        return snapshot

    async def insert_interview(user_id):
        rows.append(user_id)

    env = dict(count_interviews=count_interviews, insert_interview=insert_interview, QuotaExceeded=ValueError)
    exec(code, env)
    await asyncio.gather(env["create_interview"](1), env["create_interview"](1))
    require(len(rows) == 2, "Unexpected exercise result")
    print("PASS   Reproduced the intentional quota exercise with fake storage. Two requests saw zero.")


def sql_for_checks():
    sql = blocks(read(DOCS / "database-design.md"), "sql")
    reviewed("\n".join(sql), "86427d26f5574b27ed2ec82567d14a591f120c01fd7b2e69b5e468a80c2c502a", "SQL")
    schema, save, claim, queries = sql

    # Fixed values for this exercise only. Real applications must bind parameters.
    def sample(seq, epoch, remaining):
        return (save.replace(":seq", str(seq)).replace(":epoch", str(epoch))
                .replace(":remaining", str(remaining)).replace(":text", "'A valid answer'")
                .replace(":answer_id", f"'10000000-0000-0000-0000-00000000000{seq}'"))

    cases = read(HERE / "database_cases.sql")
    for marker, replacement in {
        "@schema@": schema, "@current_answer@": sample(1, 2, 550000),
        "@repeat_answer@": sample(1, 2, 450000), "@stale_answer@": sample(2, 1, 350000),
        "@claim@": claim, "@queries@": queries,
        ":session": "(SELECT id FROM interview_sessions WHERE user_id = :me)",
        ":me": "'00000000-0000-0000-0000-000000000001'",
        ":last_id": "'ffffffff-ffff-ffff-ffff-ffffffffffff'",
        ":last_created_at": "'infinity'::timestamptz",
    }.items():
        cases = cases.replace(marker, replacement)
    # Standalone -j accepts commands separated by a semicolon and two newlines.
    # Leave the procedural test block intact, including its internal semicolons.
    prefix, body, suffix = cases.split("$case$")
    return (prefix.replace(";\n", ";\n\n") + "$case$" + body + "$case$"
            + suffix.replace(";\n", ";\n\n")).rstrip() + "\n\n"


def check_database():
    require((PG / "initdb.exe").is_file() and (PG / "postgres.exe").is_file(),
            f"PostgreSQL 18 tools missing at {PG}. Use --basic for the other checks.")
    sql = sql_for_checks()
    with tempfile.TemporaryDirectory(prefix="review-pg-", dir=HERE) as temp:
        data = Path(temp) / "cluster"
        password = Path(temp) / "pw"
        password.write_text(secrets.token_urlsafe(32), encoding="ascii")
        init = subprocess.run([PG / "initdb.exe", "-D", data, "-U", "reviewer", "--auth=scram-sha-256",
                               "--pwfile", password, "--no-sync", "--no-locale", "--encoding=UTF8"],
                              capture_output=True, timeout=90, text=True)
        require(init.returncode == 0, init.stderr)
        if "restricted token" in init.stderr:
            print("NOTE   Windows reported a restricted-token warning during initdb. Temporary setup succeeded.")
        run = subprocess.run([PG / "postgres.exe", "--single", "-D", data, "-j", "postgres"],
                             input=sql, capture_output=True, timeout=45, text=True)
        require(run.returncode == 0 and not re.search("ERROR:|FATAL:|PANIC:", run.stderr), run.stderr[:1600])
        require('completed = "done"' in run.stdout, "SQL did not finish")
        print("PASS   PostgreSQL ran all four SQL blocks. Second active interview rejected.")
        flags = dict(re.findall(r'1: (\w+) = "([tf])"', run.stdout))
        for field, label in [
            ("schema_ok", "15 tables created"),
            ("current_ok", "A current tab saves an answer and updates the timer"),
            ("claim_ok", "A running job is skipped before expiry"),
            ("reclaim_ok", "An expired job can be reclaimed"),
            ("retry_leaves_clock_alone", "Duplicate answer changed the timer from 550 to 450 seconds"),
            ("stale_tab_rejected", "An old tab saved an answer after the first UPDATE matched zero rows"),
            ("evaluations_stay_together", "A report for A accepted a link to a turn from B"),
        ]:
            require(field in flags, f"Missing database result {field}")
            result(flags[field] == "t", label)
    print("PASS   Temporary database removed. No network listener started.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--basic", action="store_true", help="Skip the PostgreSQL checks")
    args = parser.parse_args()
    check_documents()
    check_money()
    asyncio.run(check_exercise())
    if args.basic:
        print("SKIP   Database tests (--basic)")
    else:
        check_database()
    print(f"\nFinished with {len(FINDINGS)} design findings. This does not start or certify an app.")
    return 1 if FINDINGS else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"CHECK INCOMPLETE: {exc}")
        raise SystemExit(2)
