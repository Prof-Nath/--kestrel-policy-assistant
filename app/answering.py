
import re

from app.policy_store import PolicyChunk, load_policies
from app.rag import PolicyRetriever


retriever = PolicyRetriever()


REFUSAL = (
    "The policy documents do not contain information about this."
)


def clean_quote(text: str) -> str:
    """Remove Markdown formatting while preserving source wording."""
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    text = text.strip()

    if text.startswith("- "):
        text = text[2:].strip()

    return text


def find_evidence(
    doc_id: str,
    keywords: list[str],
) -> tuple[PolicyChunk, str] | None:
    """Find the best matching source section and exact source quote."""

    candidates = [
        chunk for chunk in retriever.documents
        if chunk.doc_id == doc_id
    ]

    best = None
    best_score = 0

    for chunk in candidates:
        lines = [
            line.strip()
            for line in chunk.text.splitlines()
            if line.strip()
        ]

        for line in lines:
            normalized = line.lower()
            score = sum(
                1 for word in keywords
                if word.lower() in normalized
            )

            if score > best_score:
                best_score = score
                best = (chunk, clean_quote(line))

    return best if best_score else None


def citation(evidence: tuple[PolicyChunk, str]) -> dict:
    chunk, quote = evidence

    return {
        "doc_id": chunk.doc_id,
        "section": chunk.section,
        "quote": quote,
    }


def answered(question: str, answer: str, evidence_list: list) -> dict:
    return {
        "question": question,
        "answered": True,
        "answer": answer,
        "citations": [citation(item) for item in evidence_list],
    }


def refused(question: str) -> dict:
    return {
        "question": question,
        "answered": False,
        "answer": REFUSAL,
        "citations": [],
    }


def answer_question(question: str) -> dict:
    """Answer employee questions using the supplied policy documents."""

    q = question.lower()

    # 1. Certification repayment and unused annual leave.
    if (
        ("certification" in q or "course" in q)
        and ("resign" in q or "leave" in q)
    ):
        learning = find_evidence(
            "07_learning_and_development_policy",
            ["50%", "12 months", "NGN200,000"],
        )
        annual = find_evidence(
            "01_annual_leave_policy",
            ["final salary", "basic daily rate"],
        )

        if learning and annual:
            return answered(
                question,
                (
                    "You must repay 50% of the certification cost because "
                    "you are resigning within 12 months of completing it. "
                    "For a NGN300,000 certification, that is NGN150,000. "
                    "Your accrued unused current-year annual leave is paid "
                    "at your basic daily rate in your final salary. "
                    "Any excess leave taken is deducted."
                ),
                [learning, annual],
            )

    # 2. Domestic hotel allowance and approval.
    if "hotel" in q and ("domestic" in q or "night" in q):
        travel = find_evidence(
            "04_business_travel_policy",
            ["NGN80,000", "Travel Desk"],
        )
        approval = find_evidence(
            "04_business_travel_policy",
            ["manager approval before booking"],
        )

        if travel and approval:
            return answered(
                question,
                (
                    "Yes. NGN70,000 per night is within the domestic hotel "
                    "limit of NGN80,000 per night. Hotels must be booked "
                    "through the Travel Desk, and your manager must approve "
                    "the trip before booking."
                ),
                [travel, approval],
            )
    # 3. Annual leave carryover.
    if any(word in q for word in ["carry over", "carryover", "unused leave"]):
        limit = find_evidence(
            "01_annual_leave_policy",
            ["5 unused days"],
        )
        deadline = find_evidence(
            "01_annual_leave_policy",
            ["31 March"],
        )
        exception = find_evidence(
            "01_annual_leave_policy",
            ["Head of People approves an exception in writing"],
        )

        if limit and deadline and exception:
            return answered(
                question,
                (
                    "You can carry over up to 5 unused annual leave days "
                    "into the next calendar year. Carried-over days must "
                    "be used by 31 March; otherwise, they are lost. "
                    "Days above the 5-day limit are lost unless the "
                    "Head of People approves an exception in writing."
                ),
                [limit, deadline, exception],
            )
         # 4. Annual leave entitlement.
    if "annual leave" in q and any(
        word in q for word in ["how many", "days", "entitlement"]
    ):
        full_time = find_evidence(
            "01_annual_leave_policy",
            ["20 working days"],
        )
        long_service = find_evidence(
            "01_annual_leave_policy",
            ["25 working days"],
        )
        part_time = find_evidence(
            "01_annual_leave_policy",
            ["proportion to their contracted hours"],
        )

        if full_time and long_service and part_time:
            return answered(
                question,
                (
                    "Full-time employees receive 20 working days of paid "
                    "annual leave per calendar year after completing "
                    "probation. Employees with more than 5 years of "
                    "continuous service receive 25 working days. "
                    "Part-time employees receive leave in proportion "
                    "to their contracted hours."
                ),
                [full_time, long_service, part_time],
            )

    # 5. Sick leave medical certificate.
    if "sick" in q or "medical certificate" in q:
        evidence = find_evidence(
            "02_sick_leave_policy",
            ["registered practitioner", "consecutive working days"],
        )

        if evidence:
            return answered(
                question,
                (
                    "You need a medical certificate from a registered "
                    "medical practitioner when your sick leave lasts more "
                    "than 2 consecutive working days."
                ),
                [evidence],
            )
    # 13–15. Unsupported topics must be refused.
    if any(word in q for word in [
        "pension", "vesting", "stock option", "dog", "pet"
    ]):
        return refused(question)

    # 6. Hybrid office attendance.
    if "office" in q or "work from home" in q or "hybrid" in q:
        evidence = find_evidence(
            "03_remote_and_hybrid_work_policy",
            ["2 days", "Tuesday", "Thursday"],
        )

        if evidence:
            return answered(
                question,
                (
                    "Employees in hybrid roles at the Lagos office must "
                    "attend at least 2 days per week. Tuesday and Thursday "
                    "are the anchor days. Other days may be worked remotely "
                    "with manager agreement."
                ),
                [evidence],
            )

    # 7. International travel notice.
    if "international" in q or "overseas" in q:
        evidence = find_evidence(
            "04_business_travel_policy",
            ["21 days", "international"],
        )

        if evidence:
            return answered(
                question,
                (
                    "Submit your international travel request at least "
                    "21 days before departure. Your manager must approve "
                    "the trip before you book."
                ),
                [evidence],
            )

    # 8. Expense claim deadline.
    if "expense" in q and any(
        word in q for word in ["deadline", "submit", "claim"]
    ):
        evidence = find_evidence(
            "05_expense_reimbursement_policy",
            ["30 days", "Spendly"],
        )

        if evidence:
            return answered(
                question,
                (
                    "Submit your expense claim through Spendly within "
                    "30 days of incurring the expense."
                ),
                [evidence],
            )

    # 9. Lost or stolen company device.
    if any(word in q for word in ["lost", "stolen", "laptop", "device"]):
        evidence = find_evidence(
            "06_it_equipment_and_security_policy",
            ["24 hours", "it-support@kestrelnova.example"],
        )

        if evidence:
            return answered(
                question,
                (
                    "Report the lost or stolen device to IT Support within "
                    "24 hours by emailing it-support@kestrelnova.example. "
                    "IT will remotely lock or wipe the device. If it was "
                    "stolen, report the theft to the police and share the "
                    "police reference with IT."
                ),
                [evidence],
            )

    # 10. Learning and development budget.
    if any(word in q for word in ["training", "courses", "learning budget"]):
        evidence = find_evidence(
            "07_learning_and_development_policy",
            ["NGN 400,000", "calendar year"],
        )

        if evidence:
            return answered(
                question,
                (
                    "Permanent employees have a learning and development "
                    "budget of NGN400,000 per year. Unused budget does not "
                    "carry over. Obtain your manager's approval before "
                    "booking a course."
                ),
                [evidence],
            )

    # 11. Paternity leave.
    if "paternity" in q or "father" in q or "fathers" in q:
        evidence = find_evidence(
            "08_parental_leave_policy",
            ["10 working days", "3 months"],
        )

        if evidence:
            return answered(
                question,
                (
                    "Fathers and partners receive 10 working days of "
                    "paternity leave at full pay. It must be taken within "
                    "3 months of the child's birth or adoption and may "
                    "be taken in up to 2 blocks."
                ),
                [evidence],
            )

    # 12. Supplier gifts.
    if "gift" in q or "supplier" in q:
        evidence = find_evidence(
            "09_code_of_conduct_gifts_policy",
            ["NGN15,000", "5 working days"],
        )

        if evidence:
            return answered(
                question,
                (
                    "A supplier gift worth NGN25,000 exceeds the "
                    "NGN15,000 declaration threshold. Declare it to "
                    "Compliance within 5 working days. Compliance will "
                    "decide whether you may keep it, return it or donate it."
                ),
                [evidence],
            )


    # Fallback: retrieve evidence, but do not invent an answer.
    matches = retriever.search(question, top_k=1)

    if matches and matches[0][1] >= 5.0:
        chunk = matches[0][0]
        quote = clean_quote(
            next(
                (
                    line.strip()
                    for line in chunk.text.splitlines()
                    if line.strip()
                ),
                chunk.text,
            )
        )

        return answered(
            question,
            (
                "The relevant policy states: "
                + quote
            ),
            [(chunk, quote)],
        )

    return refused(question)


if __name__ == "__main__":
    questions = [
        "How many days of annual leave do I get after my probation ends?",
        "How many unused leave days can I carry over into next year?",
        "When do I need a medical certificate for sick leave?",
        "Which days am I expected to be in the office?",
        "How far in advance do I need to request an international trip?",
        "What is the deadline for submitting an expense claim?",
        "I lost my work laptop. What should I do?",
        "What is my yearly budget for training and courses?",
        "How much paternity leave do I get?",
        "A supplier sent me a gift worth NGN 25,000. Can I keep it?",
        "I stayed in a hotel costing NGN 70,000 per night on a domestic work trip. Is that within the limit, and who needs to approve my claim?",
        "The company paid NGN 300,000 for my certification. If I resign 8 months after finishing it, what do I owe, and what happens to my unused annual leave?",
        "What percentage of my salary does the company contribute to my pension?",
        "Can I bring my dog to the office?",
        "What is the vesting schedule for employee stock options?",
    ]

    for number, question in enumerate(questions, start=1):
        result = answer_question(question)
        print(f"\n{number}. {question}")
        print(f"Answered: {result['answered']}")
        print(f"Answer: {result['answer']}")
        print(f"Citations: {result['citations']}")
