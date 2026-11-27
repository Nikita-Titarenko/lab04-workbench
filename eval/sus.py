"""System Usability Scale helpers."""

from __future__ import annotations


def sus_score(answers: list[int]) -> float:
    if len(answers) != 10:
        raise ValueError("SUS requires 10 answers")
    if any(a < 1 or a > 5 for a in answers):
        raise ValueError("SUS answers must be in range [1..5]")

    total = 0
    for idx, answer in enumerate(answers, start=1):
        if idx % 2 == 1:
            total += answer - 1
        else:
            total += 5 - answer
    return total * 2.5
