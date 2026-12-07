"""Run the WhatsApp order desk on the five demo cases.

Live mode (default) calls SIE for real and needs SIE_API_KEY.
Dry-run mode uses each case's ground truth in place of the SIE calls,
so the rules, guard and ledger JSON can be checked without a key.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orderdesk import agent, cases  # noqa: E402
from orderdesk.sie_client import SIE, SIENotConfigured  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="WhatsApp order desk demo")
    parser.add_argument("--mode", choices=["live", "dry-run"], default="live")
    parser.add_argument("--case", default=None, help="run one case id")
    parser.add_argument("--list-cases", action="store_true")
    args = parser.parse_args()
    if args.list_cases:
        for case in cases.CASES:
            print("%s - %s (%s, %s)" % (case["id"], case["title"], case["format"], case["language"]))
        return 0
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(base_dir, "out")
    os.makedirs(out_dir, exist_ok=True)
    sie = None
    if args.mode == "live":
        try:
            sie = SIE()
        except SIENotConfigured as exc:
            print("ERROR: %s" % exc)
            print("Run with --mode dry-run to check the rules without a key.")
            return 2
    selected = cases.CASES
    if args.case:
        selected = [cases.get_case(args.case)]
    failures = 0
    try:
        for case in selected:
            result = agent.process_case(case, sie=sie, base_dir=base_dir)
            print(agent.summarise(result))
            print(json.dumps(result, indent=2))
            with open(os.path.join(out_dir, case["id"] + ".json"), "w") as fh:
                json.dump(result, fh, indent=2)
            if result["verdict"] != "PASS":
                failures += 1
            print()
    finally:
        if sie is not None:
            sie.close()
    print("verdicts: %d passed, %d failed" % (len(selected) - failures, failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
