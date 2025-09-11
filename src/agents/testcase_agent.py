from __future__ import annotations

from pathlib import Path
import json
from typing import List, Dict
import argparse

from src.core import chat, pick_requirement, parse_json_safely, to_rows, write_csv, write_json

#ROOT = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
REQ_DIR = ROOT / "data" / "requirements"
OUT_DIR = ROOT / "outputs" / "testcases_generated"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = OUT_DIR / "testcases.csv"
LAST_RAW_JSON = OUT_DIR / "last_raw.json"

SYSTEM_PROMPT = """ You are a senior QA assistant.
Think step-by-step about the requirement and produce ONLY a JSON array of
test cases using this schema:

[
  {
    "id": "TC-001",
    "title": "Short test title",
    "steps": ["step 1", "step 2"],
    "expected": "Expected result",
    "priority": "High|Medium|Low"
  }
]

Rules:
- Return JSON ONLY (no prose, no fences).
- Provide 7 test cases for a typical requirement.
- Steps should be short, imperative, and precise.
"""

USER_TEMPLATE = 'Requirement:;\n """{requirement_text}"""'

Message = Dict[str, str]

def main() -> None:

    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", help="Path to requirement txt file")
    parser.add_argument("-i", "--input", dest="input_flag", help="(Deprecated) Path to requirement txt file")
    args = parser.parse_args()

    chosen =  args.input or args.input_flag

    req_path = pick_requirement(chosen, REQ_DIR)
    requirement_text = req_path.read_text(encoding="utf-8").strip()

    messages: List[Message] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_TEMPLATE.format(requirement_text=requirement_text)}
    ]

    raw = chat(messages)

    try:
        cases = parse_json_safely(raw, LAST_RAW_JSON)
    except Exception as e:
        nudge = (
            raw + "\n\nThe JSON is malformed. Please fix it and return ONLY the JSON array of test cases as specified."
        )
        try:
            cases = parse_json_safely(nudge, LAST_RAW_JSON)
        except Exception as e2:
            raise RuntimeError(f"Failed to parse JSON after nudge: {e2}. See {LAST_RAW_JSON}")

    rows = to_rows(cases)
    write_csv(rows, OUT_CSV)

    #print(f"Generated {len(cases)} test cases for requirement in {req_path.name.relative_to(ROOT)}")
    #print(f" Raw model output saved at : {LAST_RAW_JSON.relative_to(ROOT)}")

    print(f"✅ Wrote {len(rows)} test cases to: {OUT_CSV.relative_to(ROOT)}")
    print(f"ℹ️  Raw model output saved at: {LAST_RAW_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()