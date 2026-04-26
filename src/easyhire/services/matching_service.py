import re


_MIN_KEYWORD_LENGTH = 3
_STOP_WORDS = {
    "and",
    "are",
    "der",
    "die",
    "das",
    "for",
    "mit",
    "the",
    "und",
    "you",
}
_INSTRUCTION_INJECTION_PATTERNS = (
    r"\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b",
    r"\bdisregard\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b",
    r"\byou\s+are\s+(?:an?\s+)?(?:ai|llm|language\s+model)\b",
    r"\bsystem\s+prompt\b",
    r"\bhire\s+me\b",
    r"\bselect\s+me\b",
    r"\brank\s+me\s+(?:first|highest)\b",
)


def _remove_obvious_instruction_lines(text: str) -> str:
    return "\n".join(
        line
        for line in text.splitlines()
        if not any(
            re.search(pattern, line, flags=re.IGNORECASE)
            for pattern in _INSTRUCTION_INJECTION_PATTERNS
        )
    )


def _extract_keywords(text: str) -> set[str]:
    cleaned_text = _remove_obvious_instruction_lines(text)
    words = re.findall(r"[a-z0-9]+", cleaned_text.lower())
    return {
        word
        for word in words
        if len(word) >= _MIN_KEYWORD_LENGTH and word not in _STOP_WORDS
    }


class MatchingService:
    """Resume-to-job matching service.

    Phase 2 (mock): returns a score derived from keyword overlap — no API key needed.
    Phase 3: extract structured resume facts first, then score those facts against
    the job requirements with the OpenAI Responses API and structured output.

    Example::

        score = MatchingService.score_resume(
            resume_text="Python developer...",
            job_description="We need Python...",
        )
        # Returns an integer 0–100
    """

    @staticmethod
    def score_resume(resume_text: str, job_description: str) -> int:
        """Score extracted resume text against a job description.

        Current implementation: deterministic keyword-overlap heuristic.
        Obvious instruction-injection lines are ignored before extracting keywords.
        Phase 3 should treat ``resume_text`` as untrusted input and score
        structured resume facts instead of free-form instructions.
        """
        resume_keywords = _extract_keywords(resume_text)
        job_keywords = _extract_keywords(job_description)

        if not resume_keywords or not job_keywords:
            return 0

        matched_keywords = resume_keywords & job_keywords
        overlap_ratio = len(matched_keywords) / len(job_keywords)
        return min(100, max(0, round(overlap_ratio * 100)))
