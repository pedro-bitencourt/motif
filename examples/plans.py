"""A registered, non-executable document: a research plan and what is required of it.

The specification mixes native CUE (plan.cue: periods, a defaulted status)
with Python-built information (milestones with structured alternatives).
Requirements are data; evidence arrives from execution; `determined()` tells
them apart.
"""

from pathlib import Path

from motif.core import Information, Registry, Result

HERE = Path(__file__).parent

Milestone = Information(title=str, completed=bool, evidence=str | None) & Information.any_of(
    {"completed": False},
    {"completed": True, "evidence": str})          # done only with its evidence named

Plan = Information.load(HERE / "plan.cue")["#Plan"] & {
    "workstreams": list[Information(milestones=list[Milestone])]}

plans = Registry("plans", output=Plan)             # every document here must be a Plan

DECEMBER = {
    "title": "Interconnection reform and solar entry",
    "period": "December 2026",
    "workstreams": [{"name": "Data", "milestones": [
        {"title": "Queue panel built", "completed": True, "evidence": "release 2026-12-01"},
        {"title": "Codebook reviewed", "completed": False, "evidence": None}]}],
    "status": "draft",                             # stated: the runtime never completes a value
    "requirements": {"recoverable": True, "tests_passed": True},
}
plans.register("december", DECEMBER)


checks = Registry("checks")


@checks(effects={"process"})
def run_tests(release: str) -> Result:
    """Run the release's test suite; what it establishes is information, not the return value."""
    report = {"release": release, "suite": "dev", "failed": 0}
    return Result(report, {"tests_passed": report["failed"] == 0})
