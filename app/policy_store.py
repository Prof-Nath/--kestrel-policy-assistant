
from dataclasses import dataclass
from pathlib import Path
import re


POLICY_DIR = Path(__file__).resolve().parent.parent / "policies"


@dataclass
class PolicyChunk:
    doc_id: str
    section: str
    heading: str
    text: str


def load_policies() -> list[PolicyChunk]:
    """Load policy documents and split them into numbered sections."""

    if not POLICY_DIR.exists():
        raise FileNotFoundError(
            f"Policy directory not found: {POLICY_DIR}"
        )

    chunks = []

    for file_path in sorted(POLICY_DIR.glob("*.md")):
        content = file_path.read_text(encoding="utf-8-sig")

        # Find numbered top-level Markdown headings.
        headings = list(
            re.finditer(
                r"^##\s+(\d+)\.\s+(.+?)\s*$",
                content,
                flags=re.MULTILINE,
            )
        )

        if not headings:
            continue

        for index, match in enumerate(headings):
            section_number = match.group(1)
            heading_title = match.group(2).strip()

            start = match.end()
            end = (
                headings[index + 1].start()
                if index + 1 < len(headings)
                else len(content)
            )

            section_content = content[start:end].strip()

            # Keep paragraphs and bullet groups intact.
            paragraphs = re.split(r"\n\s*\n", section_content)

            for paragraph in paragraphs:
                text = paragraph.strip()

                if not text:
                    continue

                chunks.append(
                    PolicyChunk(
                        doc_id=file_path.stem,
                        section=section_number,
                        heading=heading_title,
                        text=text,
                    )
                )

    if not chunks:
        raise ValueError(
            f"No numbered policy sections found in {POLICY_DIR}"
        )

    return chunks


if __name__ == "__main__":
    policy_chunks = load_policies()

    print(f"Loaded {len(policy_chunks)} policy chunks.")

    for chunk in policy_chunks[:5]:
        print(
            f"\n{chunk.doc_id} | "
            f"Section {chunk.section}: {chunk.heading}"
        )
        print(chunk.text[:250])
