# 0006: Google sign-in with our own sessions

**Status:** Proposed, 22 December 2026

**Decision.** Sign in with Google (OpenID Connect with PKCE), using a maintained library. Our server creates a random session, stores its hash, and sends a secure cookie.

**Why.** No passwords to store, reset or leak. No monthly fee. Sessions can be ended instantly. You learn how sign-in really works.

**Alternatives.** Hosted services such as Clerk or Auth0: quick and capable, but another vendor holding user data. Our own passwords: the most risk for the least value. JWT in the browser: hard to cancel.

**Downsides.** People without a Google account cannot join at first; add an emailed link later. We must get cookies and CSRF right.

**Change our mind if** more than a few early users cannot or will not use Google.
