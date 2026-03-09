# Probability — JEE Knowledge Base

## Basic Probability
- P(A) = (Favorable outcomes) / (Total outcomes)
- 0 ≤ P(A) ≤ 1
- P(A') = 1 - P(A)
- P(A ∪ B) = P(A) + P(B) - P(A ∩ B)
- P(A ∩ B) = 0 if A and B are mutually exclusive
- Common mistake: assuming events are mutually exclusive when they are not

## Conditional Probability
- P(A|B) = P(A ∩ B) / P(B), P(B) ≠ 0
- P(A ∩ B) = P(A|B) × P(B) = P(B|A) × P(A)
- Independent events: P(A ∩ B) = P(A) × P(B)
- Independent ≠ Mutually exclusive
- Common mistake: confusing independence with mutual exclusivity

## Bayes' Theorem
- P(A|B) = P(B|A) × P(A) / P(B)
- Total probability: P(B) = Σ P(B|Aᵢ) × P(Aᵢ)
- Use when: given posterior, find prior probability
- Common mistake: not identifying all partition events for total probability

## Combinatorial Probability
- Equally likely outcomes: P = C(favorable)/C(total)
- Ordered selection (matters): use permutations
- Unordered selection (doesn't matter): use combinations
- Common mistake: using combinations when order matters

## Binomial Distribution
- X ~ B(n, p): n trials, probability p of success each trial
- P(X = k) = C(n,k) × pᵏ × (1-p)^(n-k)
- Mean: μ = np
- Variance: σ² = np(1-p)
- Standard deviation: σ = √(np(1-p))
- Conditions: fixed n, independent trials, constant p, binary outcome
- Common mistake: applying binomial when trials are not independent

## Expected Value and Variance
- E(X) = Σ xᵢ × P(X = xᵢ)
- E(aX + b) = aE(X) + b
- Var(X) = E(X²) - [E(X)]²
- Var(aX + b) = a²Var(X)
- E(X + Y) = E(X) + E(Y) always
- Var(X + Y) = Var(X) + Var(Y) only if X, Y independent

## Geometric Distribution
- P(first success on kth trial) = (1-p)^(k-1) × p
- Mean: 1/p
- Minimum number of trials for P(at least one success) > threshold:
  - 1 - (1-p)ⁿ > threshold → solve for n

## Dice Problems
- Single die: P(any face) = 1/6
- Two dice sum probabilities:
  - Sum = 2: 1/36, Sum = 3: 2/36, Sum = 4: 3/36
  - Sum = 5: 4/36, Sum = 6: 5/36, Sum = 7: 6/36
  - Sum = 8: 5/36, Sum = 9: 4/36, Sum = 10: 3/36
  - Sum = 11: 2/36, Sum = 12: 1/36
- P(sum = 7) = 6/36 = 1/6 — most likely sum for two dice

## Cards
- Total: 52 cards, 4 suits, 13 cards each
- Face cards: 12 (J, Q, K of each suit)
- Aces: 4
- Red cards: 26, Black cards: 26

## Balls in Bag (with/without replacement)
- With replacement: probabilities constant each draw, use product rule
- Without replacement: probabilities change each draw, adjust denominator
- Common mistake: not adjusting denominator after each draw without replacement

## Common Pitfalls
- Always check: with or without replacement?
- Always check: mutually exclusive or independent?
- For "at least one" problems: use complement P(at least one) = 1 - P(none)
- For ordered vs unordered: read problem carefully
- Verify: all probabilities sum to 1