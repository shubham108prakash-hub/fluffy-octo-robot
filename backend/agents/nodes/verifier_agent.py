import json
from pydantic import BaseModel
from typing import Optional, List
from backend.agents.nodes.llms.llm_client import LLMService
from backend.agents.prompts.verifier_prompt import VERIFIER_SYSTEM_PROMPT_TEMPLATE

llm_service = LLMService()


class VerifyResult(BaseModel):
    is_correct: bool = True
    confidence: float = 0.5
    verification_notes: str = ""
    issues: List[str] = []
    suggested_correction: Optional[str] = None
    needs_human_review: bool = False
    review_reason: Optional[str] = None


class VerifierAgent:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.response = None

    def verify(
        self,
        problem_text: str,
        solution: dict,
        final_answer: str,
        topic: str = "",
        constraints: list = None,
        provider: str = "groq",
        model: str = "llama-3.3-70b-versatile",
    ) -> VerifyResult:
        """
        Verify a solver's output for correctness, domain validity, and edge cases.
        """
        query = f"""
        Problem: {problem_text}
        Topic: {topic}
        Constraints: {constraints or []}

        Proposed Solution:
        {json.dumps(solution, indent=2) if isinstance(solution, dict) else solution}

        Final Answer: {final_answer}
        """

        try:
            response = self.llm_service.chat(
                provider=provider,
                model=model,
                prompt_template=VERIFIER_SYSTEM_PROMPT_TEMPLATE,
                query=query,
            )
            raw = response.strip().strip("```json").strip("```").strip()
            data = json.loads(raw)
            result = VerifyResult(**data)
        except Exception as e:
            # On failure, return a cautious result that triggers human review
            result = VerifyResult(
                is_correct=True,
                confidence=0.5,
                verification_notes=f"Verification failed: {e}",
                issues=["Verification agent encountered an error"],
                needs_human_review=True,
                review_reason="Verifier could not complete analysis — please review.",
            )

        self.response = result
        return result


if __name__ == "__main__":
    agent = VerifierAgent(llm_service)
    result = agent.verify(
        problem_text="Solve x^2 + 5x + 6 = 0",
        solution={"steps": ["Factor: (x+2)(x+3)=0", "x=-2 or x=-3"]},
        final_answer="x = -2 or x = -3",
        topic="algebra",
    )
    print(f"Correct: {result.is_correct}")
    print(f"Confidence: {result.confidence}")
    print(f"Notes: {result.verification_notes}")
    print(f"Issues: {result.issues}")
    print(f"Needs Review: {result.needs_human_review}")
