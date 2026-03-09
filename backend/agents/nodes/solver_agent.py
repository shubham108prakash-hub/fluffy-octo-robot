from backend.agents.nodes.llms.llm_client import LLMService
from backend.agents.prompts.solver_prompt import SOLVER_SYSTEM_PROMPT_TEMPLATE

llm_service = LLMService()

def solver_agent_method(question, context_from_vdb, provider="groq", model="openai/gpt-oss-120b"):

    query = f"""
        Problem: {question}

        Relevant Formulas and Concepts:
        {context_from_vdb}
    """

    response = llm_service.chat(
        provider=provider,
        model=model,
        prompt_template=SOLVER_SYSTEM_PROMPT_TEMPLATE,
        query=query
    )

    return response


if __name__ == "__main__":

    question = """
Let |X| denote the number of elements in a set X.
Let S = {1, 2, 3, 4, 5, 6} be a sample space, where each 
element is equally likely to occur.

If A and B are INDEPENDENT events associated with S, then 
find the number of ordered pairs (A, B) such that:

    1 <= |B| < |A|
    """

    context = """
    
    """

    solution = solver_agent_method(
        question=question,
        context_from_vdb=context
    )

    print(f"Question: {question}")
    print(f"Solution: {solution}")