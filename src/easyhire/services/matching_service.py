class MatchingService:
    """AI-powered CV-to-job matching service.

    Phase 2 (mock): returns a score derived from keyword overlap — no API key needed.
    Phase 3: replace ``score_cv`` body with a real OpenAI API call.

    Example::

        score = MatchingService.score_cv(cv_text="Python developer...", job_description="We need Python...")
        # Returns an integer 0–100
    """

    @staticmethod
    def score_cv(cv_text: str, job_description: str) -> int:
        """Score a CV against a job description and return a match percentage (0–100).

        Current implementation: deterministic keyword-overlap heuristic.
        Phase 3: send ``cv_text`` and ``job_description`` to the OpenAI Chat API,
        parse the numeric score from the response, and return it.
        """
        if not cv_text or not job_description:
            return 0

        cv_words = set(cv_text.lower().split())
        job_words = set(job_description.lower().split())

        if not job_words:
            return 0

        overlap_ratio = len(cv_words & job_words) / len(job_words)
        raw_score = overlap_ratio * 120  # scale: full overlap → ~120, clipped to 100
        return min(100, max(0, round(raw_score)))
