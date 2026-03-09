from pydantic import BaseModel
from typing import Optional, List
from backend.agents.nodes.llms.llm_client import LLMService
from backend.agents.prompts.parser_prompt import PARSER_SYSTEM_PROMPT_TEMPLATE

llm_service = LLMService()

class ParseResult(BaseModel):
    status: str
    problem_text: str = ""
    topic: Optional[str] = None
    variables: List[str] = []
    constraints: List[str] = []
    needs_clarification: bool = False
    reason: Optional[str] = None
    followup_question: Optional[str] = None


class ParserAgent:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.response = None

    def parse_input(
        self,
        user_input: str,
        system_prompt: str,
        provider: str = "groq",
        model: str = "openai/gpt-oss-120b"
    ) -> ParseResult:
        
        response = self.llm_service.chat_structured(
            provider=provider,
            model=model,
            prompt_template=system_prompt,
            query=user_input,
            schema=ParseResult
        )
        self.response = response
        return response


if __name__ == "__main__":
    parser_agent = ParserAgent(llm_service)

    test_inputs = [
    # PASS — JEE Advanced long complex problems (15 detailed ones)
    
    # JEE Advanced 2023 Paper 1 Mathematics Q7 (Parabola, normal, area)
    # "Let P be a point on the parabola y² = 4ax, where a > 0. The normal to the parabola at P meets the x-axis at a point Q. The area of the triangle PFQ, where F is the focus of the parabola, is 120. If the slope m of the normal and a are both positive integers, then the pair (a, m) is",
    
    # # JEE Advanced 2023 Paper 1 Mathematics Q4 (Limits, piecewise)
    # "Let f: (0,1) → ℝ be the function defined as f(x) = n if x ∈ [1/(n+1), 1/n) where n ∈ ℕ. Let g: (0,1) → ℝ be a function such that ∫_{x-1}^x (t²/(2 - t)) dt < g(x) < ∫_x^{x+1/2} (t²/(2 - t)) dt for all x ∈ (0,1). Then lim_{x→0⁺} [f(x) - g(x)]",
    
    # # JEE Advanced 2022 Paper 2 Q1 (Trigonometry, inequalities)
    # "Let α and β be real numbers such that -π/4 < β < 0 < α < π/4. If sin(α + β) = 1/3 and cos(α - β) = 2/3, then the greatest integer less than or equal to [sin α / cos β + cos α / sin β + cos β / sin α + sin β / cos α]² is",
    
    # # JEE Advanced 2023 Paper 1 Q9 (Piecewise area)
    # "Let n ≥ 2 be a natural number and f: [0,1] → ℝ be the function defined by a piecewise linear function with segments in intervals [0,1/n], [1/n,2/n], etc. If n is such that the area bounded by x=0, x=1, y=0, y=f(x) is 1/4, then the maximum value of f is",
    
    # # Probability conditional (JEE Advanced style)
    # "A bag contains 4 red, 3 blue, and 5 green balls. Two balls are drawn without replacement. Given that the first ball drawn is red, find the probability that the second ball is not green. Also find the expected number of red balls drawn in 2 draws.",
    
    # # Matrix eigenvalues (JEE Advanced level)
    # "Let A = [[2, 1, 0], [1, 3, 1], [0, 1, 2]]. Find the eigenvalues and corresponding eigenvectors of A. Verify that eigenvectors corresponding to distinct eigenvalues are orthogonal.",
    
    # # Calculus integration by parts
    # "Evaluate the definite integral from 0 to π/2 of x * sin(x) * cos(x) dx using integration by parts. Verify the result by differentiating your answer.",
    
    # # Arithmetic progression detailed
    # "If the sum of first n terms of an AP is 3n² + 5n, find the first term, common difference, and the 20th term. Also find the sum of terms from the 10th to the 20th term inclusive.",
    
    # # Polynomial critical points (original complex)
    # "Let f(x) = x^3 - 6x^2 + 11x - 6. Find all critical points, classify them as local maxima or minima, find the intervals where f is concave up and concave down, and sketch the behavior of f as x approaches positive and negative infinity.",
    
    # # Area between curves
    # "Find the area of the region bounded by the curves y = x^3 - 3x^2 + 2x and y = x^2 - x between their points of intersection. Clearly identify all intersection points and set up the integral.",
    
    # # Particle motion kinematics
    # "A particle moves along a straight line such that its displacement at time t is given by s(t) = t^3 - 6t^2 + 9t + 2. Find when the particle is at rest, its maximum displacement in the first 5 seconds, and total distance travelled from t=0 to t=4.",
    
    # # Rational function analysis
    # "Let f(x) = (x^2 - 4) / (x^2 - x - 2). Find all vertical and horizontal asymptotes, removable discontinuities if any, and evaluate lim x->2 f(x) and lim x->infinity f(x).",
    
    # # Binomial probability
    # "Two dice are thrown simultaneously 5 times. Find the probability that a sum of 7 appears exactly 3 times. Also find the mean and variance of the number of times sum 7 appears in 5 throws.",
    
    # Matrix inverse detailed
    # "Find the inverse of the matrix A = [[1, 2, 3], [0, 1, 4], [5, 6, 0]] using row reduction. Verify your answer by computing A * A^-1 and confirm it equals the identity matrix.",
    
    # Complex number geometry (JEE Advanced style)
    # "Let z1, z2, z3 be complex numbers such that |z1| = |z2| = |z3| = 1 and z1 + z2 + z3 = 3. If ω is a primitive cube root of unity, then |z1 + ωz2 + ω²z3| equals",
    
    # FAIL — incomplete/generic problems (10 as original)
    # "Let f(x) be a differentiable function. Find all critical points, classify them as local maxima or minima, and find the intervals of increase and decrease.",
    # "A bag contains some red and blue balls. Two balls are drawn without replacement. Find the probability that both balls are red.",
    # "Find the area enclosed between the two curves between their points of intersection. Set up the integral and evaluate it.",
    # "Let A be a square matrix. Find its eigenvalues and eigenvectors. Verify that eigenvectors are orthogonal.",
    # "Evaluate the definite integral of f(x) from a to b using integration by parts.",
    # "The sum of the first n terms of a series is given by S(n). Find the nth term and the 20th term of the series.",
    # "A particle moves along a straight line. Find when the particle is at rest and the total distance travelled in the first 5 seconds.",
    # "Find all vertical and horizontal asymptotes of the rational function and evaluate the limit as x approaches infinity.",
    "Two dice are thrown n times. Find the probability that a sum of 7 appears exactly k times.",
    # "Find the inverse of the matrix A using row reduction and verify by multiplying A with its inverse.",
    ]


    for user_input in test_inputs:
        response = parser_agent.parse_input(user_input, PARSER_SYSTEM_PROMPT_TEMPLATE)
        print(f"\nInput:              {user_input}")
        print(f"Status:             {response.status}")
        print(f"Topic:              {response.topic}")
        print(f"Variables:          {response.variables}")
        print(f"Constraints:        {response.constraints}")
        print(f"Needs Clarification:{response.needs_clarification}")
        print(f"Reason:             {response.reason}")
        print(f"Followup:           {response.followup_question}")