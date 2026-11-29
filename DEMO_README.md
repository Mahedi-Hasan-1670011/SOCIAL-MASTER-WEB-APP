# DEMO: Git commit date manipulation

**This branch (`demo/date-manipulation`) is a classroom demonstration, not the real project history.**

Every commit on this branch has a message starting with `[DEMO]`. The commit authors, emails and dates
(30 Sep 2026 to 30 Nov 2026, about 5 to 7 days apart) were **set by hand** with the
`GIT_AUTHOR_DATE`, `GIT_COMMITTER_DATE`, `GIT_AUTHOR_NAME` and `GIT_AUTHOR_EMAIL` environment variables.
The files were actually committed on **1 December 2026**. The real history is on `main`.

## What this demonstrates

- Git stores author and committer name, email and timestamp as plain text supplied by the committer.
- Nobody verifies them. Anyone can create commits that claim any date and any person.
- So commit dates and authorship alone are **not proof** of who did the work or when.

## How to verify real authorship

- GitHub **push events and the audit log** (timestamps come from GitHub's servers).
- **GPG / SSH signed commits** (the "Verified" badge on GitHub).
- Pull requests, issue links and Jira history, which carry server-side timestamps.

## How it was done

```powershell
$env:GIT_AUTHOR_NAME    = "Some Name"
$env:GIT_AUTHOR_EMAIL   = "some@email.com"
$env:GIT_AUTHOR_DATE    = "2026-10-12T14:35:20+06:00"
$env:GIT_COMMITTER_DATE = $env:GIT_AUTHOR_DATE
git commit -m "[DEMO] message"
```
