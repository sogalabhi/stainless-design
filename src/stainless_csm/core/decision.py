"""The decision path: which rule applies, and why, as plain questions and answers.

Every engine result carries a tuple of :class:`DecisionStep`, built where the engine makes its
branch choices (never re-derived by a front end). The website draws it as a "which rule applies?"
map for people who do not know the clauses (docs/ui-redesign-plan.md, section 2a): the question
first, the clause as a small badge for experts.
"""

from dataclasses import dataclass, replace

from stainless_csm.core.trace import Source


@dataclass(frozen=True, slots=True)
class DecisionStep:
    """One question the method asks, the answer for this section, and the rule that follows."""

    question: str  # plain language, with the value that decides it
    answer: str  # what applies here, in plain language
    clause: str  # the clause or formula the answer leads to, e.g. "B.6.3.1(2), B.18"
    source: Source  # where the rule (or the typed choice) comes from

    def __post_init__(self) -> None:
        for name in ("question", "answer", "clause"):
            if not getattr(self, name).strip():
                raise ValueError(f"A decision step needs a {name}.")


def prefixed(steps: tuple[DecisionStep, ...], label: str) -> tuple[DecisionStep, ...]:
    """The steps of one component run with its name in front of each question, so several runs
    (compression, bending about each axis) can sit in one path."""
    return tuple(replace(step, question=f"{label}: {step.question}") for step in steps)
