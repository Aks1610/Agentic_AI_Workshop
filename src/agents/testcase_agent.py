from __future__ import annotations

from pathlib import Path
import json
from pyexpat.errors import messages
from typing import List, Dict
import argparse

from src.core import chat, pick_requirement, parse_json_safely, to_rows, write_csv, write_json

from langchain.prompts import PromptTemplate

#ROOT = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
REQ_DIR = ROOT / "data" / "requirements"
OUT_DIR = ROOT / "outputs" / "testcases_generated"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = OUT_DIR / "testcases.csv"
LAST_RAW_JSON = OUT_DIR / "last_raw.json"
PROMPT_DIR = ROOT / "src" / "core" / "prompts"

SYSTEM_PROMPT = (PROMPT_DIR / "testcase_system.txt").read_text(encoding="utf-8").strip()

USER_TEMPLATE_STR = (PROMPT_DIR / "testcase_user.txt").read_text(encoding="utf-8").strip()

USER_TEMPLATE = PromptTemplate.from_template(USER_TEMPLATE_STR)

Message = Dict[str, str]

def main() -> None:

    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", help="Path to requirement txt file")
    parser.add_argument("-i", "--input", dest="input_flag", help="(Deprecated) Path to requirement txt file")
    args = parser.parse_args()

    # Configure logging for the process (simple default; agents may override)
    import logging

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    logger = logging.getLogger(__name__)


    chosen =  args.input or args.input_flag

    req_path = pick_requirement(chosen, REQ_DIR)
    requirement_text = req_path.read_text(encoding="utf-8").strip()

    messages: List[Message] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_TEMPLATE.format(requirement_text=requirement_text)}
    ]

    logger.debug("Calling chat: provider payload msgs=%d (sys=1,user=1)", len(messages))

    raw = chat(messages)

    try:
        cases = parse_json_safely(raw, LAST_RAW_JSON)
    except Exception as e:
        logger.exception(
            "Initial parse_json_safely failed; will nudge and retry. Raw saved at %s",
            LAST_RAW_JSON,
        )
        nudge = (
            raw + "\n\nThe JSON is malformed. Please fix it and return ONLY the JSON array of test cases as specified."
        )
        try:
            cases = parse_json_safely(nudge, LAST_RAW_JSON)
        except Exception as e2:
            logger.error("Could not parse model output after nudge; see %s", LAST_RAW_JSON)
            raise RuntimeError(f"Failed to parse JSON after nudge: {e2}. See {LAST_RAW_JSON}")

    rows = to_rows(cases)
    write_csv(rows, OUT_CSV)

    #print(f"Generated {len(cases)} test cases for requirement in {req_path.name.relative_to(ROOT)}")
    #print(f" Raw model output saved at : {LAST_RAW_JSON.relative_to(ROOT)}")

    #print(f"✅ Wrote {len(rows)} test cases to: {OUT_CSV.relative_to(ROOT)}")
    #print(f"ℹ️  Raw model output saved at: {LAST_RAW_JSON.relative_to(ROOT)}")

    logger.info("✅ Wrote %d test cases to: %s", len(rows), OUT_CSV.relative_to(ROOT))
    logger.info("ℹ️  Raw model output saved at: %s", LAST_RAW_JSON.relative_to(ROOT))


if __name__ == "__main__":
    main()