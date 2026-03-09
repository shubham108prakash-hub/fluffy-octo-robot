import json
from pydantic import BaseModel
from typing import Optional
from backend.agents.nodes.parser_agent import ParseResult, ParserAgent
from backend.agents.nodes.llms.llm_client import LLMService
from backend.agents.prompts.router_prompt import ROUTER_SYSTEM_PROMPT_TEMPLATE
from backend.agents.prompts.parser_prompt import PARSER_SYSTEM_PROMPT_TEMPLATE

llm_service = LLMService()

class RouteResult(BaseModel):
    route_intent: str
    difficulty: str
    reasoning: str

class RouterAgent:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.response = None

    def route(
        self,
        parsed_result: ParseResult,
        user_input: str = "",
        provider: str = "groq",
        model: str = "llama-3.3-70b-versatile"
    ) -> RouteResult:

        query = f"""
        Original User Input: {user_input}
        Parsed Problem: {parsed_result.problem_text}
        Topic: {parsed_result.topic}
        Variables: {parsed_result.variables}
        Constraints: {parsed_result.constraints}
        """

        response = self.llm_service.chat(
            provider=provider,
            model=model,
            prompt_template=ROUTER_SYSTEM_PROMPT_TEMPLATE,
            query=query
        )
        raw = response.strip().strip("```json").strip("```").strip()
        data = json.loads(raw)
        result = RouteResult(**data)
        self.response = result
        return result


if __name__ == "__main__":

    parser_agent = ParserAgent(llm_service)
    router_agent = RouterAgent(llm_service)

    test_inputs = [
        # SOLVE
        "Solve x^2 + 5x + 6 = 0",
        "Find the eigenvalues of matrix A = [[2,1],[1,3]]",
        # "Evaluate the definite integral from 0 to pi/2 of x*sin(x)*cos(x) dx",
        # "Let A = [[1,2,3],[0,1,4],[5,6,0]]. Find the inverse using row reduction.",
        # EXPLAIN
        "Explain what integration by parts means",
        # "What are eigenvalues and why do they matter?",
        # RESOURCE
        "Give me all probability formulas",
        # "List all differentiation rules",
    ]

    for user_input in test_inputs:
        parsed = parser_agent.parse_input(user_input, PARSER_SYSTEM_PROMPT_TEMPLATE)

        routed = router_agent.route(parsed, user_input=user_input)

        print(f"\nInput:      {user_input}")
        print(f"Difficulty: {routed.difficulty}")
        print(f"Reasoning:  {routed.reasoning}")