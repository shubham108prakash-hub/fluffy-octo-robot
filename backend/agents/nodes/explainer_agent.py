import json
from pydantic import BaseModel
from typing import Optional, List
from backend.agents.nodes.llms.llm_client import LLMService
from backend.agents.prompts.explainer_prompt import EXPLAINER_SYSTEM_PROMPT_TEMPLATE

llm_service = LLMService()


class ExplainResult(BaseModel):
    intuition: str = ""
    key_concepts: List[str] = []
    explanation: str = ""
    common_mistakes: List[str] = []
    exam_tips: List[str] = []
    related_topics: List[str] = []


class ExplainerAgent:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.response = None

    def explain(
        self,
        problem_text: str,
        solution: dict,
        final_answer: str,
        topic: str = "",
        difficulty: str = "",
        provider: str = "groq",
        model: str = "llama-3.3-70b-versatile",
    ) -> ExplainResult:
        """
        Generate a student-friendly explanation for a solved math problem.
        """
        query = f"""
        Problem: {problem_text}
        Topic: {topic}
        Difficulty: {difficulty}

        Solution:
        {json.dumps(solution, indent=2) if isinstance(solution, dict) else solution}

        Final Answer: {final_answer}
        """

        try:
            response = self.llm_service.chat(
                provider=provider,
                model=model,
                prompt_template=EXPLAINER_SYSTEM_PROMPT_TEMPLATE,
                query=query,
            )
            raw = response.strip().strip("```json").strip("```").strip()
            data = json.loads(raw)
            result = ExplainResult(**data)
        except Exception as e:
            # On failure, return a basic result
            result = ExplainResult(
                intuition="Unable to generate detailed explanation.",
                explanation=f"Explanation generation failed: {e}",
            )

        self.response = result
        return result


if __name__ == "__main__":
    agent = ExplainerAgent(llm_service)
    result = agent.explain(
        problem_text="Solve x^2 + 5x + 6 = 0",
        solution={"steps": ["Factor: (x+2)(x+3)=0", "x=-2 or x=-3"]},
        final_answer="x = -2 or x = -3",
        topic="algebra",
        difficulty="easy",
    )
    print(f"Intuition: {result.intuition}")
    print(f"Key Concepts: {result.key_concepts}")
    print(f"Explanation: {result.explanation[:200]}...")
