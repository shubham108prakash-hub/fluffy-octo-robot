"""
Human-in-the-Loop (HITL) Handler

Manages HITL trigger conditions and state for the Math Mentor application.

HITL triggers when:
  1. OCR/ASR confidence is low
  2. Parser detects ambiguity (needs_clarification = true)
  3. Verifier is not confident (confidence < threshold)
  4. Solver confidence is low
  5. Verifier found issues (is_correct = false)
  6. User explicitly requests re-check

HITL flow:
  - Human can approve / edit / reject solution
  - Approved corrections are stored as learning signals in memory
"""

import logging
from typing import Optional
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger("hitl_handler")


class HITLStatus(str, Enum):
    NOT_NEEDED = "not_needed"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CORRECTED = "corrected"


class HITLTrigger(str, Enum):
    OCR_LOW_CONFIDENCE = "ocr_low_confidence"
    ASR_LOW_CONFIDENCE = "asr_low_confidence"
    PARSER_AMBIGUITY = "parser_ambiguity"
    VERIFIER_UNSURE = "verifier_unsure"
    VERIFIER_FOUND_ERROR = "verifier_found_error"
    USER_REQUEST = "user_request"
    LOW_SOLVER_CONFIDENCE = "low_solver_confidence"


@dataclass
class HITLState:
    """Tracks the current HITL state for a session."""
    status: HITLStatus = HITLStatus.NOT_NEEDED
    trigger: Optional[HITLTrigger] = None
    trigger_reason: str = ""
    original_answer: str = ""
    corrected_answer: str = ""
    reviewer_comment: str = ""
    confidence_at_trigger: float = 0.0


# ── Threshold configuration ───────────────────────────────────────────────────
# These are intentionally set lower than before to actually trigger HITL
# in realistic scenarios where the LLM isn't 100% sure.

VERIFIER_CONFIDENCE_THRESHOLD = 0.80   # was 0.7 — now triggers more often
SOLVER_CONFIDENCE_THRESHOLD = 0.70     # was 0.6 — now triggers more often
OCR_CONFIDENCE_THRESHOLD = 0.7


# ── HITL decision logic ───────────────────────────────────────────────────────

def check_hitl_needed(
    needs_clarification: bool = False,
    parser_reason: str = "",
    verifier_confidence: float = 1.0,
    verifier_needs_review: bool = False,
    verifier_review_reason: str = "",
    verifier_is_correct: bool = True,
    verifier_issues: list = None,
    solver_confidence: float = 1.0,
    ocr_confidence: float = 1.0,
    asr_confidence: float = 1.0,
    user_requested: bool = False,
) -> HITLState:
    """
    Evaluate all trigger conditions and return an HITLState.

    Priority order:
      1. User explicitly requests → always trigger
      2. Verifier found the solution is WRONG → always trigger
      3. Parser ambiguity → trigger
      4. Verifier unsure (low confidence or explicit flag) → trigger
      5. Low solver confidence → trigger
      6. Verifier found issues but still marked correct → trigger
      7. Low OCR confidence → trigger
      8. Low ASR confidence → trigger
    """

    # 1. User explicitly requests re-check
    if user_requested:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.USER_REQUEST,
            trigger_reason="User requested manual review of the solution.",
        )

    # 2. Verifier found the solution is WRONG → always trigger
    if not verifier_is_correct:
        issues_text = ""
        if verifier_issues:
            issues_text = " Issues: " + "; ".join(verifier_issues[:3])
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.VERIFIER_FOUND_ERROR,
            trigger_reason=f"Verifier determined the solution is incorrect.{issues_text}",
            confidence_at_trigger=verifier_confidence,
        )

    # 3. Parser detects ambiguity
    if needs_clarification:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.PARSER_AMBIGUITY,
            trigger_reason=parser_reason or "Parser detected ambiguous or incomplete input.",
        )

    # 4. Verifier is not confident (explicit flag OR low confidence)
    if verifier_needs_review or verifier_confidence < VERIFIER_CONFIDENCE_THRESHOLD:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.VERIFIER_UNSURE,
            trigger_reason=verifier_review_reason or f"Verifier confidence ({verifier_confidence:.0%}) below threshold ({VERIFIER_CONFIDENCE_THRESHOLD:.0%}).",
            confidence_at_trigger=verifier_confidence,
        )

    # 5. Low solver confidence
    if solver_confidence < SOLVER_CONFIDENCE_THRESHOLD:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.LOW_SOLVER_CONFIDENCE,
            trigger_reason=f"Solver confidence ({solver_confidence:.0%}) below threshold ({SOLVER_CONFIDENCE_THRESHOLD:.0%}).",
            confidence_at_trigger=solver_confidence,
        )

    # 6. Verifier found issues but still marked correct — flag for review
    if verifier_issues and len(verifier_issues) > 0:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.VERIFIER_UNSURE,
            trigger_reason=f"Verifier marked correct but flagged {len(verifier_issues)} issue(s): {'; '.join(verifier_issues[:2])}",
            confidence_at_trigger=verifier_confidence,
        )

    # 7. Low OCR confidence
    if ocr_confidence < OCR_CONFIDENCE_THRESHOLD:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.OCR_LOW_CONFIDENCE,
            trigger_reason=f"OCR confidence ({ocr_confidence:.0%}) is low — extracted text may be inaccurate.",
            confidence_at_trigger=ocr_confidence,
        )

    # 8. Low ASR confidence
    if asr_confidence < OCR_CONFIDENCE_THRESHOLD:
        return HITLState(
            status=HITLStatus.PENDING_REVIEW,
            trigger=HITLTrigger.ASR_LOW_CONFIDENCE,
            trigger_reason=f"Audio transcription confidence ({asr_confidence:.0%}) is low.",
            confidence_at_trigger=asr_confidence,
        )

    return HITLState(status=HITLStatus.NOT_NEEDED)


def approve_solution(hitl_state: HITLState, comment: str = "") -> HITLState:
    """Mark solution as approved by human reviewer."""
    hitl_state.status = HITLStatus.APPROVED
    hitl_state.reviewer_comment = comment
    logger.info(f"HITL: Solution approved. Comment: {comment}")
    return hitl_state


def reject_solution(hitl_state: HITLState, comment: str = "") -> HITLState:
    """Mark solution as rejected by human reviewer."""
    hitl_state.status = HITLStatus.REJECTED
    hitl_state.reviewer_comment = comment
    logger.info(f"HITL: Solution rejected. Comment: {comment}")
    return hitl_state


def correct_solution(
    hitl_state: HITLState,
    corrected_answer: str,
    comment: str = "",
) -> HITLState:
    """Mark solution as corrected by human reviewer."""
    hitl_state.status = HITLStatus.CORRECTED
    hitl_state.corrected_answer = corrected_answer
    hitl_state.reviewer_comment = comment
    logger.info(f"HITL: Solution corrected. New answer: {corrected_answer[:100]}")
    return hitl_state


def get_hitl_badge(hitl_state: HITLState) -> tuple:
    """
    Returns (emoji, label, color) for UI rendering.
    """
    badges = {
        HITLStatus.NOT_NEEDED:     ("✅", "Auto-verified", "green"),
        HITLStatus.PENDING_REVIEW: ("⏳", "Pending Review", "orange"),
        HITLStatus.APPROVED:       ("👍", "Human Approved", "green"),
        HITLStatus.REJECTED:       ("👎", "Human Rejected", "red"),
        HITLStatus.CORRECTED:      ("✏️", "Human Corrected", "blue"),
    }
    return badges.get(hitl_state.status, ("❓", "Unknown", "gray"))
