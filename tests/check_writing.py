"""The writing skill is the one editor pass for every message (Tom, 2026-11-28
to 2026-12-01): a general guide, "Writing That Works", with an email and a chat
addendum (and a document addendum, Tom, 2026-12-23), and SKILL.md's steps from the reviewed Google Doc. Tom's two comments
on the Doc, checklist items 1-14, the progress-report question, calls left out
and the reaction-only answer are all present, and the email skill points to it.

    python3 tests/check_writing.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins/yudame/skills/writing"


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()) if path.is_file() else ""


def main() -> int:
    skill, guide = flat(SKILL / "SKILL.md"), flat(SKILL / "references/writing-that-works.md")
    email, chat = flat(SKILL / "references/email.md"), flat(SKILL / "references/chat.md")
    documents = flat(SKILL / "references/documents.md")
    wrong = []
    must = {
        "guide": (guide, [
            "# Writing That Works",
            '"Do it now" also means: if the work is not done, do not send the message yet. Go look into it or close the loop, then write when you have something finished to say. Getting more done is better than sending a progress report.',
            'Avoid formal phrases that add nothing. Keep small words like "the", though: they give the hard-working words room to breathe.',
            "Then say the fix you propose, then your next step, with anything you need from the reader (money, people, a yes) inside that step. This sets the order, not a length limit.",
            'Sentences are short, with no idioms and no slashes, and they keep small words like "the".',
            "12. The message reports finished work, not progress on work you could still do first.",
            "## Other channels",
            # Tom, 2026-12-23: the attention a piece needs decides its opening.
            "### How much attention do you need?",
            "the reader has to choose to keep reading, so open with why.",
            "### Inside a line, put the setting first",
            "Plain points dressed as insights:**",
        ]),
        "document addendum": (documents, ["# Documents that work (document addendum)", "more than about a minute of the reader's attention", "Start with why.**", "Order it as a story.**", "Detail only the next step.**"]),
        "email addendum": (email, ["# Writing Emails That Work (email addendum)", "Sign-off:** your name, and nothing else.", "say in one line what each one is, and check it is attached before you send.", "Hope this email finds you well"]),
        "chat addendum": (chat, ["when you are writing any message that is not an email: a chat reply or a thread post on Slack, Telegram, iMessage or any other chat.", "a chat message should be a few lines", "readable on a phone in 30 seconds, about one thing the reader can answer or act on in a line, with at most one ask.", "When several things are happening at once, a message mentions only what is both urgent and important, one at a time.", "Everything else waiting on the reader goes on their desk sheet", "A low-priority item never rides along in a message about an urgent one.", "Never one message holding them all, and never a burst of them.", "while the reader is answering, ask one at a time, most important first", "When they are not answering now, ask only a question that is both urgent and important.", "I have 8 things to run by you at some point; they're on your desk sheet.", "A list of questions belongs on a desk sheet, in an email or in a document, never in a chat message.", "A reaction can be the whole answer", "answer in the thread the message came from", "Tone:** in a team chat, warm and short, like a teammate."]),
        "SKILL.md": (skill, [
            "(references/writing-that-works.md)", "(references/email.md)", "(references/chat.md)", "(references/documents.md)",
            "(references/chat.md) for every message that is not an email: a chat reply or a thread post on Slack, Telegram, iMessage or any other chat.",
            "I first write out everything that might be said, in full, without trying to follow the guide.",
            "send only that version",
            "Before editing, I ask whether this is a progress report I should not send yet",
            "Calls stay out",
            "When a reaction is the whole answer, no text is sent, so there is nothing to edit.",
            # Tom, 2026-12-23: from his own editor skill.
            "Everything else goes to them as a suggestion beside the draft, and they decide.",
            "An edited draft gets the pass again.",
        ]),
    }
    for where, (text, phrases) in must.items():
        for phrase in phrases:
            if phrase not in text:
                wrong.append(f"{where} lacks: {phrase[:70]}")
    items = re.findall(r"## Checklist before you send(.*?)## Other channels", guide)
    numbers = re.findall(r"(?:^| )(\d+)\. ", items[0]) if items else []
    if numbers != [str(n) for n in range(1, 15)]:
        wrong.append(f"checklist is not items 1-14: {numbers}")
    # Tom, Doc comments 2026-12-03: an addendum that says to read the guide does not restate it.
    for where, text, restated in (
        ("email addendum", email, "End on your last useful sentence"),
        ("email addendum", email, "attach or link the detail"),
        ("chat addendum", chat, "general guide's calm tone"),
        # Tom, 2026-12-25: a dense chat message is the defect; length alone is no longer the rule.
        ("chat addendum", chat, "**Length:**"),
        # Tom, 2026-12-26: the rest goes on the reader's desk sheet, not a numbered page beside the message.
        ("chat addendum", chat, "with every question numbered"),
        ("SKILL.md", skill, "(Telegram, Slack)"),
        ("document addendum", documents, "lead with the answer"),
    ):
        if restated in text:
            wrong.append(f"{where} still has: {restated}")
    if "Each line comes from my existing" in chat:
        wrong.append("chat addendum keeps the review note to Tom")
    if "(../writing/references/email.md)" not in flat(ROOT / "plugins/yudame/skills/email/SKILL.md"):
        wrong.append("the email skill does not point to the writing skill's email addendum")
    for line in wrong:
        print(f"FAIL {line}")
    print("ok" if not wrong else f"{len(wrong)} failed")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
