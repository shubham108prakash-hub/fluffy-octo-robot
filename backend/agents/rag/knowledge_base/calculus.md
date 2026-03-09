# Calculus — JEE Knowledge Base

## Limits
- lim x→0 (sin x / x) = 1
- lim x→0 (tan x / x) = 1
- lim x→0 (1 - cos x) / x² = 1/2
- lim x→∞ (1 + 1/x)^x = e
- lim x→0 (eˣ - 1) / x = 1
- lim x→0 (ln(1+x)) / x = 1
- L'Hôpital's Rule: if lim gives 0/0 or ∞/∞, differentiate numerator and denominator separately
- Squeeze theorem: if g(x) ≤ f(x) ≤ h(x) and lim g = lim h = L, then lim f = L
- Common mistake: applying L'Hôpital when limit is not indeterminate

## Differentiation Rules
- Power rule: d/dx(xⁿ) = nxⁿ⁻¹
- Product rule: d/dx(uv) = u'v + uv'
- Quotient rule: d/dx(u/v) = (u'v - uv') / v²
- Chain rule: d/dx(f(g(x))) = f'(g(x)) × g'(x)
- d/dx(sin x) = cos x
- d/dx(cos x) = -sin x
- d/dx(tan x) = sec²x
- d/dx(eˣ) = eˣ
- d/dx(ln x) = 1/x
- d/dx(aˣ) = aˣ ln a
- Implicit differentiation: differentiate both sides w.r.t x, treat y as function of x

## Standard Derivatives
- d/dx(sin⁻¹x) = 1/√(1-x²)
- d/dx(cos⁻¹x) = -1/√(1-x²)
- d/dx(tan⁻¹x) = 1/(1+x²)
- d/dx(xˣ) = xˣ(1 + ln x) — use logarithmic differentiation

## Applications of Derivatives
- Critical points: f'(x) = 0 or f'(x) undefined
- Local maxima: f'(x) changes + to -
- Local minima: f'(x) changes - to +
- Second derivative test: f''(x) < 0 → maxima, f''(x) > 0 → minima
- Inflection point: f''(x) = 0 and changes sign
- Concave up: f''(x) > 0
- Concave down: f''(x) < 0
- Monotone increasing: f'(x) > 0
- Monotone decreasing: f'(x) < 0
- Common mistake: not checking endpoints for global extrema on closed interval

## Integration — Standard Formulas
- ∫xⁿ dx = xⁿ⁺¹/(n+1) + C, n ≠ -1
- ∫1/x dx = ln|x| + C
- ∫eˣ dx = eˣ + C
- ∫sin x dx = -cos x + C
- ∫cos x dx = sin x + C
- ∫sec²x dx = tan x + C
- ∫1/√(1-x²) dx = sin⁻¹x + C
- ∫1/(1+x²) dx = tan⁻¹x + C
- ∫aˣ dx = aˣ/ln a + C

## Integration Techniques

### Integration by Parts
- ∫u dv = uv - ∫v du
- LIATE rule for choosing u: Logarithm, Inverse trig, Algebraic, Trigonometric, Exponential
- Common mistake: wrong choice of u and dv

### Substitution
- Identify inner function g(x), substitute u = g(x)
- Replace dx with du/g'(x)
- Change limits when definite integral

### Partial Fractions
- For (px+q)/((x-a)(x-b)): A/(x-a) + B/(x-b)
- For repeated roots (x-a)²: A/(x-a) + B/(x-a)²
- For irreducible quadratic (x²+bx+c): (Ax+B)/(x²+bx+c)

### Trigonometric Integrals
- sin²x = (1 - cos 2x)/2
- cos²x = (1 + cos 2x)/2
- sin x cos x = sin 2x / 2

## Definite Integrals — Properties
- ∫_a^b f(x)dx = -∫_b^a f(x)dx
- ∫_a^b f(x)dx = ∫_a^c f(x)dx + ∫_c^b f(x)dx
- ∫_0^a f(x)dx = ∫_0^a f(a-x)dx (King's property)
- ∫_0^2a f(x)dx = 2∫_0^a f(x)dx if f(2a-x) = f(x)
- ∫_-a^a f(x)dx = 2∫_0^a f(x)dx if f is even, 0 if f is odd

## Area Under Curves
- Area between f(x) and x-axis: ∫_a^b |f(x)| dx
- Area between two curves: ∫_a^b |f(x) - g(x)| dx
- Find intersection points first, then integrate
- Common mistake: not using absolute value when curve dips below x-axis

## Differential Equations
- Separable: dy/dx = f(x)g(y) → ∫dy/g(y) = ∫f(x)dx
- Linear first order: dy/dx + P(x)y = Q(x)
  - Integrating factor: μ = e^(∫P(x)dx)
  - Solution: y × μ = ∫Q(x) × μ dx

## Common Pitfalls
- Always add +C for indefinite integrals
- Check continuity before applying FTC
- For area problems, always sketch and check sign of integrand
- Verify limits of substitution when doing substitution in definite integrals