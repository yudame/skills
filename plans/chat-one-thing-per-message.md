# Chat: one thing per message

Tom, 2026-12-25: messages to a client owner were "often too dense" to answer in a chat when many things were happening at once. In the two weeks read, none of nine morning briefs got a reply; each held four to six items and up to five asks, the ask last or buried. The chat addendum's only length rule was "a few lines", with 600 words its only number, so they passed.

## What is built

1. `writing/references/chat.md`: **Length** becomes **One thing per message** (phone-readable in 30 seconds, one thing answerable in a line, at most one ask; the rest in a file, a thread once asked, or a later message; never one message holding them all, never a burst). A new **Questions** line: one at a time while the reader is answering; otherwise one line saying how many, with the questions numbered with defaults in a file or an email. A numbered list of questions never goes in a chat message.
2. `tests/check_writing.py` asserts the new lines and that **Length:** is gone.

## Out of scope

Any hook or step that rewrites sends; the general guide; email.
