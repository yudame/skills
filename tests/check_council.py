"""The marketing-council skill's bench is whole and its source's license is
kept: every advisor file the bench table links exists and every file in
references/advisors/ is on the bench; each dossier has the template's
**Lens:** line and its section headings, read from advisor-template.md;
signature questions are paraphrase, never in quotation marks; LICENSE
carries the MIT permission notice and Corey Haines's copyright line.
The skill answers a plain marketing ask and picks the advisors itself (Tom,
2026-12-03): its description triggers on asks like improving ads, not on
convening a council or naming an advisor, and its answer opens with a
recommendation and changes, not a panel of takes.

    python3 tests/check_council.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins/yudame/skills/marketing-council"


def headings(text: str) -> list[str]:
    return re.findall(r"^## (.+?)\s*$", text, re.M)


def main() -> int:
    wrong = []
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    template = (SKILL / "references/advisor-template.md").read_text(encoding="utf-8")
    block = template.split("```markdown", 1)[1].split("```", 1)[0]
    sections = headings(block)
    if not sections:
        wrong.append("advisor-template.md has no section headings in its template block")

    description = re.search(r'^description: "(.*)"$', skill, re.M).group(1)
    for ask in ("improve their ads", "convert better", "price", "positioning"):
        if ask not in description:
            wrong.append(f"description does not trigger on the plain ask {ask!r}")
    for phrase in ("what would Ogilvy say", "ask the marketing council", "Convene"):
        if phrase.lower() in description.lower():
            wrong.append(f"description triggers on {phrase!r}; the trigger is the plain ask")
    answer = skill.split("## The answer", 1)[-1]
    for part in ("## Recommendation", "## What to change", "## Where the thinking splits", "Cheapest test"):
        if part not in answer:
            wrong.append(f"the answer template lacks {part!r}")

    linked = set(re.findall(r"\(references/advisors/([a-z-]+\.md)\)", skill))
    present = {p.name for p in (SKILL / "references/advisors").glob("*.md")}
    for name in sorted(linked - present):
        wrong.append(f"bench links {name}, which does not exist")
    for name in sorted(present - linked):
        wrong.append(f"references/advisors/{name} is not on the bench table")

    for name in sorted(present):
        text = (SKILL / "references/advisors" / name).read_text(encoding="utf-8")
        if not re.search(r"^\*\*Lens:\*\*", text, re.M):
            wrong.append(f"{name} has no **Lens:** line")
        if headings(text) != sections:
            wrong.append(f"{name} sections {headings(text)} are not the template's {sections}")
        questions = text.split("## Signature questions", 1)[-1].split("\n## ", 1)[0]
        if re.search(r"[\"“”]", questions):
            wrong.append(f"{name} quotes a signature question; they are paraphrase")

    lic = SKILL / "LICENSE"
    license_text = " ".join(lic.read_text(encoding="utf-8").split()) if lic.is_file() else ""
    for need in (
        "MIT License",
        "Copyright (c) 2025 Corey Haines",
        "The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.",
        "coreyhaines31/marketingskills",
    ):
        if need not in license_text:
            wrong.append(f"LICENSE lacks {need!r}")

    for w in wrong:
        print(w)
    print(f"{len(present)} advisors, {len(wrong)} problems")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
