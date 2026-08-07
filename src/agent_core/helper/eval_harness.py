"""
eval_harness.py

PURPOSE (plain English):

  Every time you change the parser, the retriever, a prompt, or the agent
  logic, how do you know you didn't just break something? You COULD run
  the agent by hand on a few example RFQs and eyeball the output -- but
  that doesn't scale, it's easy to fool yourself, and it gives you nothing
  to point to later ("quality improved" vs "quality improved from 80% to
  92% on the golden set").

  An eval harness solves this by turning "does this still work?" into a
  repeatable, automatic, numeric check. You write down a set of
  input -> expected_output pairs ONCE (the "golden set" below), and then
  every future change gets graded against it in seconds. This is the
  literal mechanism behind the JD's line: "improve quality systematically
  via evals, error analysis, and feedback loops that convert subjective
  issues into measurable fixes." Subjective = "this response looks off."
  Measurable = "extraction accuracy dropped from 100% to 80% after that
  last prompt change, and here are the 1 cases that broke."

TWO METRICS, kept deliberately separate because they catch different bugs:

  1. EXTRACTION ACCURACY (did rfq_parser.py read the RFQ correctly?)
     Checks the ticker `parse_rfq()` pulled out of the raw text against
     the ticker we know is correct. This isolates the very first step of
     the pipeline -- if this is wrong, everything downstream (compliance,
     retrieval, pricing) is working off bad input, so it's worth knowing
     about on its own rather than only seeing "something, somewhere, is
     wrong" from the outcome metric.

  2. OUTCOME CORRECTNESS (did the agent make the right final call?)
     Checks the agent's final status -- "quoted" / "declined" /
     "needs_clarification" -- against what should have happened. This is
     the metric the business actually cares about, but it's a downstream
     metric: it only comes out right if extraction, compliance, retrieval,
     and pricing ALL worked correctly together. A regression here tells
     you something broke; extraction accuracy helps you narrow down where.

HOW TO READ THE OUTPUT:
  Both metrics print as "X/Y (Z%)". Any failing case is printed with what
  was expected vs. what actually happened -- that printout IS the start of
  "error analysis": read the failing RFQs, look for a pattern (e.g. "every
  failure involves a ticker after a comma"), and that pattern points you
  at the actual bug to fix.

PRODUCTION NOTE: a real eval suite would add (a) faithfulness checks --
does every number in the generated response text actually trace back to a
tool call, checked programmatically rather than spot-checked by a human,
and (b) retrieval quality -- precision/recall of retrieved chunks against
a labeled "this note IS relevant to this query" set. Both are natural
extensions of this same golden-set pattern, not a different design.
"""

from dataclasses import dataclass
from typing import Optional

from agent import run_agent
from rfq_parser import parse_rfq


@dataclass
class GoldenCase:
    """One row of the golden set: an input RFQ, plus the correct answers
    we've decided ahead of time. Everything downstream is graded against
    these two fields."""
    rfq_text: str
    expected_status: str                    # "quoted" | "declined" | "needs_clarification"
    expected_ticker: Optional[str] = None    # None = this case isn't testing extraction (e.g. no ticker in the text at all)


# The golden set itself. Each case is picked to exercise a DIFFERENT path
# through the agent (see agent.py's run_agent docstring for the 7 steps),
# so a single run of this file gives you coverage across the whole pipeline,
# not just one branch of it repeated five times.
GOLDEN_SET = [
    # Clean, fully-specified RFQ -> should price successfully.
    GoldenCase("quote me 10k XYZ Dec 50 calls, 30-day vol", "quoted", "XYZ"),
    # Ticker is on the compliance restricted list -> should be declined.
    GoldenCase("need a price on ABC puts, notional 5000", "declined", "ABC"),
    # Notional exceeds the position limit for this ticker -> should be declined.
    GoldenCase("XYZ 250k calls Dec", "declined", "XYZ"),
    # Missing required fields (no ticker, no size) -> should ask for clarification.
    GoldenCase("quote me some calls please", "needs_clarification", None),
    # A different ticker, clean RFQ -> should price successfully.
    GoldenCase("DEF 2000 puts", "quoted", "DEF"),
]


def run_eval_suite():
    """
    Runs every case in GOLDEN_SET through the pipeline and scores both
    metrics described above. Returns the two accuracy numbers plus the
    list of failures, so this function can be called from a script (as
    below) or wired into a CI job that fails the build if accuracy drops.
    """
    total = len(GOLDEN_SET)
    outcome_passed = 0
    extraction_total = 0
    extraction_passed = 0
    failures = []

    for case in GOLDEN_SET:
        # --- Metric 1: extraction accuracy -----------------------------
        # Call the parser directly (skip the rest of the pipeline) so a
        # parser bug shows up here even if it happens to not change the
        # final outcome for this particular case.
        if case.expected_ticker is not None:
            extraction_total += 1
            parsed = parse_rfq(case.rfq_text)
            if parsed.ticker == case.expected_ticker:
                extraction_passed += 1

        # --- Metric 2: outcome correctness ------------------------------
        # Run the FULL agent (parse -> compliance -> retrieve -> price ->
        # generate) and check whether it landed on the right final status.
        result = run_agent(case.rfq_text)
        outcome_ok = result.status == case.expected_status
        if outcome_ok:
            outcome_passed += 1
        else:
            failures.append({
                "rfq": case.rfq_text,
                "expected": case.expected_status,
                "got": result.status,
                "message": result.message,
            })

    outcome_accuracy = outcome_passed / total
    extraction_accuracy = (extraction_passed / extraction_total) if extraction_total else None

    print(f"Outcome accuracy:    {outcome_passed}/{total} ({outcome_accuracy:.0%})")
    if extraction_accuracy is not None:
        print(f"Extraction accuracy: {extraction_passed}/{extraction_total} ({extraction_accuracy:.0%})")

    if failures:
        print("\nFailures (this is where error analysis starts -- look for a shared pattern):")
        for f in failures:
            print(f"  RFQ: {f['rfq']}")
            print(f"    expected={f['expected']} got={f['got']} message={f['message']}")

    return outcome_accuracy, extraction_accuracy, failures


if __name__ == "__main__":
    run_eval_suite()