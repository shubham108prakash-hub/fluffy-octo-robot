# Algebra — JEE Knowledge Base

## Quadratic Equations
- Standard form: ax² + bx + c = 0
- Roots: x = (-b ± √(b² - 4ac)) / 2a
- Discriminant: D = b² - 4ac
  - D > 0 → two distinct real roots
  - D = 0 → two equal real roots
  - D < 0 → two complex roots
- Sum of roots: α + β = -b/a
- Product of roots: αβ = c/a
- Common mistake: forgetting to check D before computing roots

## Vieta's Formulas
For ax³ + bx² + cx + d = 0 with roots α, β, γ:
- α + β + γ = -b/a
- αβ + βγ + γα = c/a
- αβγ = -d/a

## Arithmetic Progression (AP)
- nth term: aₙ = a + (n-1)d
- Sum of n terms: Sₙ = n/2 × (2a + (n-1)d) = n/2 × (a + l)
- If Sₙ is given: aₙ = Sₙ - Sₙ₋₁ for n ≥ 2, a₁ = S₁
- Common mistake: using n instead of (n-1) in nth term formula

## Geometric Progression (GP)
- nth term: aₙ = ar^(n-1)
- Sum of n terms: Sₙ = a(rⁿ - 1)/(r - 1) for r ≠ 1
- Sum of infinite GP: S∞ = a/(1-r) for |r| < 1
- Common mistake: applying infinite sum formula when |r| ≥ 1

## Binomial Theorem
- (a + b)ⁿ = Σ C(n,r) × a^(n-r) × bʳ, r from 0 to n
- General term: Tᵣ₊₁ = C(n,r) × a^(n-r) × bʳ
- Middle term: if n is even → T_(n/2 + 1); if n is odd → T_((n+1)/2) and T_((n+3)/2)
- C(n,r) = n! / (r!(n-r)!)

## Permutations and Combinations
- Permutation: P(n,r) = n!/(n-r)!
- Combination: C(n,r) = n!/(r!(n-r)!)
- Circular permutation: (n-1)!
- Identical objects: n!/(p!q!r!) for p,q,r identical items
- Common mistake: using permutation when order does not matter

## Logarithms
- log_b(mn) = log_b(m) + log_b(n)
- log_b(m/n) = log_b(m) - log_b(n)
- log_b(mⁿ) = n × log_b(m)
- Change of base: log_b(a) = log(a)/log(b)
- log_b(b) = 1, log_b(1) = 0
- Domain constraint: argument must be > 0, base > 0 and ≠ 1

## Inequalities
- If a > b and c > 0: ac > bc
- If a > b and c < 0: ac < bc (inequality flips)
- AM ≥ GM: (a+b)/2 ≥ √(ab) for a,b > 0
- AM-GM equality holds when a = b
- Cauchy-Schwarz: (a₁²+a₂²)(b₁²+b₂²) ≥ (a₁b₁+a₂b₂)²

## Complex Numbers
- z = a + bi, where i² = -1
- Modulus: |z| = √(a² + b²)
- Argument: θ = arctan(b/a)
- Conjugate: z̄ = a - bi
- |z|² = z × z̄
- De Moivre's theorem: (cosθ + i sinθ)ⁿ = cos(nθ) + i sin(nθ)
- Cube roots of unity: 1, ω, ω² where ω = e^(2πi/3)
  - 1 + ω + ω² = 0
  - ω³ = 1

## Sequences and Series
- Sum of first n natural numbers: n(n+1)/2
- Sum of squares: n(n+1)(2n+1)/6
- Sum of cubes: [n(n+1)/2]²
- Telescoping series: write general term as f(n) - f(n+1) and cancel

## Common Pitfalls
- Always check domain restrictions for logarithms and square roots
- Verify solutions in original equation (extraneous roots possible)
- For inequalities, flip sign when multiplying/dividing by negative
- Don't cancel variable terms without checking if they can be zero