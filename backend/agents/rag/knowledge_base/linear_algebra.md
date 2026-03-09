# Linear Algebra — JEE Knowledge Base

## Matrices — Basic Operations
- Addition: same dimensions, add element-wise
- Scalar multiplication: multiply each element by scalar
- Matrix multiplication: A(m×n) × B(n×p) = C(m×p)
  - C[i][j] = Σ A[i][k] × B[k][j]
  - Not commutative: AB ≠ BA in general
- Transpose: (Aᵀ)[i][j] = A[j][i]
- (AB)ᵀ = BᵀAᵀ
- (A⁻¹)ᵀ = (Aᵀ)⁻¹

## Determinants
- 2×2: det([[a,b],[c,d]]) = ad - bc
- 3×3 (cofactor expansion along row 1):
  det(A) = a₁₁C₁₁ + a₁₂C₁₂ + a₁₃C₁₃
  where Cᵢⱼ = (-1)^(i+j) × Mᵢⱼ (Mᵢⱼ = minor)
- det(AB) = det(A) × det(B)
- det(Aᵀ) = det(A)
- det(A⁻¹) = 1/det(A)
- det(kA) = kⁿ det(A) for n×n matrix
- det(A) = 0 ↔ A is singular (not invertible)
- Row operations effect on determinant:
  - Swap two rows: det changes sign
  - Multiply row by k: det multiplied by k
  - Add multiple of one row to another: det unchanged

## Inverse of a Matrix
- A⁻¹ exists iff det(A) ≠ 0
- AA⁻¹ = A⁻¹A = I
- 2×2 inverse: [[a,b],[c,d]]⁻¹ = (1/det) × [[d,-b],[-c,a]]
- General: A⁻¹ = adj(A) / det(A)
- Row reduction method: [A|I] → [I|A⁻¹]
- (AB)⁻¹ = B⁻¹A⁻¹
- Common mistake: wrong sign in adjugate matrix

## Eigenvalues and Eigenvectors
- Definition: Av = λv, v ≠ 0
- Characteristic equation: det(A - λI) = 0
- For 2×2: λ² - tr(A)λ + det(A) = 0
- tr(A) = sum of diagonal = sum of eigenvalues
- det(A) = product of eigenvalues
- Eigenvector for λ: solve (A - λI)v = 0
- Eigenvalues of Aⁿ are λⁿ
- Eigenvalues of A⁻¹ are 1/λ
- Symmetric matrix: all eigenvalues are real
- Symmetric matrix: eigenvectors for distinct eigenvalues are orthogonal
- Common mistake: finding eigenvalue but then solving wrong system for eigenvector

## Orthogonality
- Vectors u, v orthogonal if u·v = 0
- Orthogonal matrix Q: QᵀQ = I → Qᵀ = Q⁻¹
- Unit vector: |v| = 1
- Gram-Schmidt: orthogonalize a set of vectors
- Dot product: u·v = Σ uᵢvᵢ = |u||v|cosθ

## Rank and Nullity
- Rank: number of linearly independent rows/columns
- Nullity: dimension of null space
- Rank-Nullity theorem: rank(A) + nullity(A) = n (number of columns)
- Full rank: rank = min(m,n)
- Singular matrix: rank < n

## Systems of Linear Equations
- Consistent: at least one solution
- Inconsistent: no solution
- Unique solution: det(A) ≠ 0
- Infinite solutions: det(A) = 0 and system is consistent
- Cramer's Rule (for unique solution): xᵢ = det(Aᵢ)/det(A)
- Gaussian elimination: row reduce augmented matrix [A|b]
- Common mistake: arithmetic errors in row reduction

## Special Matrices
- Identity matrix I: Iᵢⱼ = 1 if i=j, else 0
- Diagonal matrix: non-zero only on diagonal
- Symmetric: A = Aᵀ
- Skew-symmetric: A = -Aᵀ → diagonal elements = 0
- Orthogonal: AᵀA = I
- Idempotent: A² = A
- Nilpotent: Aⁿ = 0 for some n

## Cayley-Hamilton Theorem
- Every matrix satisfies its own characteristic equation
- If characteristic polynomial is p(λ), then p(A) = 0
- Use to find A⁻¹ or powers of A without direct computation

## Common Pitfalls
- Matrix multiplication is not commutative
- Always verify det ≠ 0 before computing inverse
- Eigenvectors are not unique — any scalar multiple is also eigenvector
- Zero vector is never an eigenvector
- Check orthogonality by computing dot product, not by inspection