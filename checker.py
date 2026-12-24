"""Check short English support answers against a reference, one claim at a time."""

import argparse
import json
from pathlib import Path
from docs.grounding import audit, check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="UTF-8 policy file")
    parser.add_argument("answer", type=Path, help="UTF-8 answer file")
    parser.add_argument("--require", type=int, nargs="+", help="Required policy line numbers")
    args = parser.parse_args()
    try:
        reference = args.reference.read_text(encoding="utf-8")
        answer = args.answer.read_text(encoding="utf-8")
        results = audit(reference, answer, args.require) if args.require else check(reference, answer)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
