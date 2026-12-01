# Writing: one editor pass for every message

Tom, 2026-11-28: an editor pass on every message, not only email: write out everything that might be said, then edit it down to only what needs to be said. He asked for a general writing guide with an addendum for each channel (2026-11-28), reviewed the result as a Google Doc, added two comments (2026-11-30: "do it now" also means don't send a progress report; keep small words like "the") and said go (2026-12-01).

## What is built

1. `plugins/yudame/skills/writing/`: `references/writing-that-works.md` (the general guide, his "Writing Emails That Work" made general, plus "Other channels"), `references/email.md` and `references/chat.md` (the addenda), and `SKILL.md` holding the Doc's editor pass. Wording is the Doc's; the chat addendum drops one sentence that was a note to the reviewer ("Each line comes from my existing voice and chat rules, not from anything new.").
2. `email/SKILL.md`: Drafting links the general guide and the email addendum and asks the progress-report question first; its passes, high-stakes rule and de-slop are unchanged. `email/references/writing-emails-that-work.md` is removed: its text lives in the guide and the addendum.
3. `tests/check_writing.py` (new) and `tests/check_email.py` (links instead of the old file's sha256).

## Out of scope

Any hook or step that rewrites sends; calls; de-slop for chat.
