# Chat: only urgent and important in the message, the rest on the reader's desk sheet

Tom, 2026-12-26: "it's ok to say 'I have 8 things to run by you at some point.' And keep a sheet of items on someone's 'desk'": a message stays short, mentions only items that are both urgent and important, and is not drowned out by less critical content. Replaces the 2026-12-25 rule of one line plus a numbered file.

## What is built

1. `writing/references/chat.md`: **One thing per message** says a message mentions only what is both urgent and important, one at a time; everything else waiting on the reader goes on their desk sheet (or a file, or a later message); a low-priority item never rides along with an urgent one. **Questions**: outside a live exchange, only an urgent and important question is asked; the rest go on the desk sheet with their defaults, and the chat may say so in one line with the link ("I have 8 things to run by you at some point; they're on your desk sheet"). The numbered-file sentence goes.
2. `tests/check_writing.py` asserts the new lines and that the numbered-question sentence is gone.

## Out of scope

Any hook or step that rewrites sends; how a desk sheet is built (each agent's own); email.
