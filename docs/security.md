# Security and privacy

**Status: planned.** Engineering guidance, not legal advice.

## What we protect

1. Users' answers, resumes and reports.
2. Provider keys, which are money.
3. Accounts.
4. Trust in the scores.

## Threats and defences

| Threat | Defence | How we test it |
|---|---|---|
| Reading another user's data | `user_id` in every query; 404 for others' items | Two-user test on every endpoint |
| Stolen session cookie | `HttpOnly; Secure; SameSite=Lax`; hash stored; 14 day limit; sign out everywhere | Cookie flags checked in tests |
| **XSS**: attacker's script runs in our page | React escaping, no raw HTML, Content Security Policy | Script text in transcript and report |
| **CSRF**: another site acts as you | SameSite cookie and Origin check | Request with a foreign Origin |
| **SQL injection** | Parameterised queries through SQLAlchemy | Review; static checks |
| Other site opens our WebSocket | Origin check, one-time ticket | Wrong Origin, reused ticket |
| Prompt injection | [ai-prompts.md](ai-prompts.md) | 30 attack answers |
| Running up our bill | Quotas, limits, daily budget, emergency switch | Loop test against fakes |
| Key leaked in Git | `.env` ignored, secret scanning, `.env.example` has placeholders | Scan in CI |
| Private data in logs | Log IDs and sizes, never answers | Test that searches the logs |
| Dangerous upload (Phase 7) | PDF, DOCX and text only; check real type; 5 MB; private storage; parse with time and memory limits | Fake and oversized files |
| Vulnerable library | Lock files, automated dependency alerts | CI |

## Sign-in

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant G as Google
  B->>A: Sign in
  A-->>B: redirect with state and PKCE challenge
  B->>G: approve
  G-->>B: redirect with code
  B->>A: code and state
  A->>A: check state
  A->>G: exchange code and PKCE verifier
  G-->>A: identity token
  A->>A: verify token, find or create user
  A-->>B: secure session cookie
```

**Why server sessions instead of a JWT in the browser?** A session can be cancelled immediately. A JWT stays valid until it expires, and one kept in `localStorage` can be stolen by any script on the page. We look up one row per request, which is nothing at our size.

`state` proves the reply belongs to the request we started. PKCE makes a stolen `code` useless.

**CORS** is a browser rule about which sites may read our replies. We allow exactly our web address. It does not protect the API from non-browser programs; sign-in does.

## Secrets

Local: a `.env` file that Git ignores. Production: the host's secret store. Use separate keys for each environment. If a key leaks, revoke it first and investigate second. Never paste a key into a chat, including this one.

## Where data goes

| Data | Goes to | Known retention |
|---|---|---|
| Voice, prototype | The browser's speech service, possibly a vendor's server | Set by the vendor; tell testers |
| Voice, production | Speech-to-text provider | Deepgram: only for processing when `mip_opt_out=true` is sent. **We always send it** |
| Answers and plan | Claude | Deleted [within 30 days](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) by default, with stated exceptions |
| AI's words | Text-to-speech provider | To confirm when chosen |
| Everything stored | Our database, planned in Singapore | [Retention table](database-design.md#deletion-and-retention) |

Do not send names or emails to Claude; it does not need them.

Deepgram's [5 March 2026 changelog](https://developers.deepgram.com/changelog/2026/3/5) reportedly says opting out does not change the price. Confirm when signing up.

## Consent

- Before the first interview: a plain notice of what is processed, by whom, and why, with an unticked box.
- Saving audio is off. If ever offered, it needs its own separate consent and a visible recording sign.
- Withdrawing must be as easy as giving.

## Law

| Users in | Main rules | What it means now |
|---|---|---|
| India | Digital Personal Data Protection Act 2023 and [Rules 2025](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf) | Clear notice, consent, security, breach reporting, deletion. Most duties reportedly apply from about 13 May 2027; build for them now |
| EU, UK | GDPR | Do not market there until reviewed |

**18+ only in the MVP.** Under-18 data in India needs verifiable parental consent. Many college freshers are 17, so revisit this with a lawyer. The dates come from secondary sources; check the Gazette text.

## Before launch

- [ ] Two-user test passes on every endpoint
- [ ] Budget guard and emergency switch tested
- [ ] Deletion and export tested from start to finish
- [ ] Restore from backup tested
- [ ] Logs checked for personal data
- [ ] Dependency and secret scans clean
- [ ] Privacy notice and terms reviewed by a lawyer
- [ ] Incident plan written: who, how to switch off, whom to notify
