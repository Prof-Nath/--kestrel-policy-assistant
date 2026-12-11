
import csv
import json

from app.answering import answer_question


TESTS = [
    {
        "id": 1,
        "question": "How many days of annual leave do I get after my probation ends?",
        "answered": True,
        "keywords": ["20 working days", "after completing probation"],
        "docs": ["01_annual_leave_policy"],
        "sections": ["3"],
    },
    {
        "id": 2,
        "question": "How many unused leave days can I carry over into next year, and when do I have to use them?",
        "answered": True,
        "keywords": ["5", "31 march"],
        "docs": ["01_annual_leave_policy"],
        "sections": ["5"],
    },
    {
        "id": 3,
        "question": "When do I need a medical certificate for sick leave?",
        "answered": True,
        "keywords": ["registered", "more than 2 consecutive working days"],
        "docs": ["02_sick_leave_policy"],
        "sections": ["3"],
    },
    {
        "id": 4,
        "question": "Which days am I expected to be in the office?",
        "answered": True,
        "keywords": ["2 days per week", "tuesday", "thursday"],
        "docs": ["03_remote_and_hybrid_work_policy"],
        "sections": ["1"],
    },
    {
        "id": 5,
        "question": "How far in advance do I need to request an international trip?",
        "answered": True,
        "keywords": ["21 days", "before departure"],
        "docs": ["04_business_travel_policy"],
        "sections": ["2"],
    },
    {
        "id": 6,
        "question": "What is the deadline for submitting an expense claim?",
        "answered": True,
        "keywords": ["30 days", "spendly"],
        "docs": ["05_expense_reimbursement_policy"],
        "sections": ["2"],
    },
    {
        "id": 7,
        "question": "I lost my work laptop. What should I do?",
        "answered": True,
        "keywords": ["24 hours", "it-support", "police"],
        "docs": ["06_it_equipment_and_security_policy"],
        "sections": ["2"],
    },
    {
        "id": 8,
        "question": "What is my yearly budget for training and courses?",
        "answered": True,
        "keywords": ["400,000", "per year"],
        "docs": ["07_learning_and_development_policy"],
        "sections": ["1"],
    },
    {
        "id": 9,
        "question": "How much paternity leave do I get?",
        "answered": True,
        "keywords": ["10 working days", "full pay", "3 months"],
        "docs": ["08_parental_leave_policy"],
        "sections": ["2"],
    },
    {
        "id": 10,
        "question": "A supplier sent me a gift worth NGN 25,000. Can I keep it?",
        "answered": True,
        "keywords": ["25,000", "15,000", "5 working days", "compliance"],
        "docs": ["09_code_of_conduct_gifts_policy"],
        "sections": ["2"],
    },
    {
        "id": 11,
        "question": "I stayed in a hotel costing NGN 70,000 per night on a domestic work trip. Is that within the limit, and who needs to approve my claim?",
        "answered": True,
        "keywords": ["70,000", "80,000", "travel desk", "manager"],
        "docs": ["04_business_travel_policy"],
        "sections": ["1", "2"],
    },
    {
        "id": 12,
        "question": "The company paid NGN 300,000 for my certification. If I resign 8 months after finishing it, what do I owe, and what happens to my unused annual leave?",
        "answered": True,
        "keywords": ["150,000", "50%", "basic daily rate"],
        "docs": [
            "07_learning_and_development_policy",
            "01_annual_leave_policy",
        ],
        "sections": ["4", "6"],
    },
    {
        "id": 13,
        "question": "What percentage of my salary does the company contribute to my pension?",
        "answered": False,
    },
    {
        "id": 14,
        "question": "Can I bring my dog to the office?",
        "answered": False,
    },
    {
        "id": 15,
        "question": "What is the vesting schedule for employee stock options?",
        "answered": False,
    },
]


def evaluate_result(test, result):
    expected = test["answered"]
    actual = result.get("answered", False)

    if not expected and not actual:
        return "correct_refusal", "Unsupported question correctly refused."

    if not expected and actual:
        return "missed_refusal", "The assistant answered an unsupported question."

    if expected and not actual:
        return "wrong_refusal", "The assistant refused a supported question."

    answer = result.get("answer", "").lower()
    missing_keywords = [
        word for word in test["keywords"] if word not in answer
    ]

    citations = result.get("citations", [])
    cited_docs = {c.get("doc_id") for c in citations}
    cited_sections = {str(c.get("section")) for c in citations}

    missing_docs = [
        doc for doc in test["docs"] if doc not in cited_docs
    ]
    missing_sections = [
        section for section in test["sections"]
        if section not in cited_sections
    ]

    if missing_keywords:
        return (
            "incorrect",
            "Missing answer details: " + ", ".join(missing_keywords),
        )

    if missing_docs or missing_sections:
        details = []
        if missing_docs:
            details.append("Missing source documents: " + ", ".join(missing_docs))
        if missing_sections:
            details.append("Missing citation sections: " + ", ".join(missing_sections))
        return "partially_correct", "; ".join(details)

    return "correct", "Expected answer details and source references found."


def main():
    rows = []
    failures = 0

    for test in TESTS:
        print(f"Evaluating question {test['id']}...")

        try:
            result = answer_question(test["question"])
            outcome, notes = evaluate_result(test, result)

            rows.append({
                "id": test["id"],
                "question": test["question"],
                "answered": result.get("answered", False),
                "answer": result.get("answer", ""),
                "citations": json.dumps(result.get("citations", [])),
                "outcome": outcome,
                "notes": notes,
            })

        except Exception as error:
            failures += 1
            rows.append({
                "id": test["id"],
                "question": test["question"],
                "answered": "",
                "answer": "",
                "citations": "[]",
                "outcome": "incorrect",
                "notes": f"Execution failure: {type(error).__name__}: {error}",
            })

    columns = [
        "id",
        "question",
        "answered",
        "answer",
        "citations",
        "outcome",
        "notes",
    ]

    with open("results.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    counts = {}
    for row in rows:
        counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total questions: {len(rows)}")

    for outcome in [
        "correct",
        "partially_correct",
        "incorrect",
        "correct_refusal",
        "wrong_refusal",
        "missed_refusal",
    ]:
        print(f"{outcome}: {counts.get(outcome, 0)}")

    print(f"Execution failures: {failures}")
    print("\nSaved evaluation results to results.csv")


if __name__ == "__main__":
    main()
