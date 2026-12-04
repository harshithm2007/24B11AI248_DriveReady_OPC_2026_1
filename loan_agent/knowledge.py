"""Small offline retrieval index for the sample lender's published information."""

import re
from pathlib import Path


DEFAULT_POLICY = Path(__file__).parent / "loan_policy.md"
STOPWORDS = {
    "a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "in", "is",
    "it", "me", "my", "of", "on", "or", "the", "to", "we", "what", "when", "with",
    "you", "your",
}


class LoanKnowledge:
    def __init__(self, path: str | Path = DEFAULT_POLICY):
        self.sections: list[tuple[str, str]] = []
        current_title = ""
        current_lines: list[str] = []
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                if current_title and current_lines:
                    self.sections.append((current_title, " ".join(current_lines)))
                current_title = line[3:].strip()
                current_lines = []
            elif line.strip() and not line.startswith("# "):
                current_lines.append(line.strip())
        if current_title and current_lines:
            self.sections.append((current_title, " ".join(current_lines)))

    def search(self, query: str, limit: int = 3) -> list[str]:
        terms = {
            word for word in re.findall(r"[a-z0-9]+", query.lower())
            if len(word) > 2 and word not in STOPWORDS
        }
        if not terms:
            return []
        scored = []
        for title, body in self.sections:
            searchable = f"{title} {body}".lower()
            score = sum(searchable.count(term) + 2 * (term in title.lower()) for term in terms)
            if score:
                scored.append((score, title, body))
        scored.sort(key=lambda result: result[0], reverse=True)
        return [f"{title}: {body}" for _, title, body in scored[:limit]]
