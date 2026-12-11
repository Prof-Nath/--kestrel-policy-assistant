
import math
import re
from collections import Counter

from app.policy_store import PolicyChunk, load_policies


STOP_WORDS = {
    "a", "an", "the", "is", "are", "am", "was", "were",
    "do", "does", "did", "i", "we", "you", "my", "our",
    "me", "it", "to", "of", "for", "in", "on", "at",
    "and", "or", "but", "can", "could", "would", "should",
    "what", "when", "where", "who", "how", "much", "many",
    "get", "have", "has", "had", "be", "been", "being",
    "after", "before", "if", "this", "that", "with",
}


def tokenize(text: str) -> list[str]:
    """Normalize text into searchable terms."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in STOP_WORDS]


class PolicyRetriever:
    def __init__(self):
        self.documents = load_policies()
        self.tokenized = [
            tokenize(chunk.heading + " " + chunk.text)
            for chunk in self.documents
        ]

        self.doc_lengths = [
            len(tokens) for tokens in self.tokenized
        ]

        self.average_length = (
            sum(self.doc_lengths) / len(self.doc_lengths)
            if self.doc_lengths else 0
        )

        self.document_frequency = Counter()

        for tokens in self.tokenized:
            self.document_frequency.update(set(tokens))

    def search(
        self,
        question: str,
        top_k: int = 5,
    ) -> list[tuple[PolicyChunk, float]]:

        query_terms = tokenize(question)

        if not query_terms or not self.documents:
            return []

        k1 = 1.5
        b = 0.75
        total_documents = len(self.documents)

        scores = []

        for index, tokens in enumerate(self.tokenized):
            frequencies = Counter(tokens)
            score = 0.0

            for term in query_terms:
                frequency = frequencies.get(term, 0)

                if frequency == 0:
                    continue

                document_frequency = self.document_frequency[term]

                inverse_frequency = math.log(
                    1 + (
                        total_documents - document_frequency + 0.5
                    ) / (document_frequency + 0.5)
                )

                length = self.doc_lengths[index]

                normalization = (
                    frequency + k1 * (
                        1 - b + b * length / self.average_length
                    )
                )

                score += (
                    inverse_frequency
                    * frequency
                    * (k1 + 1)
                    / normalization
                )

            if score > 0:
                scores.append((self.documents[index], score))

        scores.sort(key=lambda item: item[1], reverse=True)

        return scores[:top_k]


if __name__ == "__main__":
    retriever = PolicyRetriever()

    print(f"Indexed {len(retriever.documents)} policy chunks.")

    question = "How many days of annual leave do I receive?"

    print(f"\nQuestion: {question}")
    print("\nTop matching evidence:")

    for chunk, score in retriever.search(question):
        print(
            f"\nScore: {score:.3f}"
            f"\nDocument: {chunk.doc_id}"
            f"\nSection: {chunk.section} - {chunk.heading}"
            f"\nEvidence: {chunk.text[:300]}"
        )
