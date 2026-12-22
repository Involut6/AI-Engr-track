import os
import json
import re
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from lead_emails import LEAD_EMAILS

load_dotenv(".env.local")

API_KEY = os.getenv("CLAUDE_API_KEY")
MODEL_NAME = "claude-haiku-5-5"

client = anthropic.Anthropic(api_key=API_KEY)

SCHEMA = {
    "name": "string or null",
    "company": "string or null",
    "budget": "string or null",
    "service_needed": "string or null",
    "urgency": '"low", "medium", or "high"',
}

SYSTEM_PROMPT = f"""You are a sales manager. You extract lead details from inbound sales emails.

Rules:
- Use only information stated in the email. If a field is not stated, use null. Never guess.
- budget: copy as written (e.g. "$5k–8k"); null if not mentioned.
- urgency: "high" = deadline within 2 weeks or words like "urgent/ASAP"; "medium" = timeline within ~2 months; "low" = no timeline or exploratory.
- Return ONLY a valid JSON object, no other text or markdown fences, with exact keys matching this schema:
{json.dumps(SCHEMA, indent=2)}"""

ALLOWED_URGENCY = {"low", "medium", "high"}


def get_completion(email_xml: str):
    message = client.messages.create(
        model=MODEL_NAME,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": email_xml},
        ],
    )
    usage = {
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens,
    }
    block_types = [getattr(block, "type", None) for block in message.content]
    text_output = "".join(
        block.text
        for block in message.content
        if getattr(block, "type", None) == "text"
    )
    return text_output, usage, block_types


def parse_and_validate(raw_output: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_output.strip())

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON: {e}\nRaw output: {raw_output}")

    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object, got {type(data).__name__}")

    if set(data.keys()) != set(SCHEMA.keys()):
        raise ValueError(f"Key mismatch. Expected {set(SCHEMA.keys())}, got {set(data.keys())}")

    if data["urgency"] not in ALLOWED_URGENCY:
        raise ValueError(f"Invalid urgency '{data['urgency']}'. Must be one of {ALLOWED_URGENCY}")

    return data


output_dir = Path("outputs")
output_dir.mkdir(exist_ok=True)

errors = []

for idx, email in enumerate(LEAD_EMAILS, start=1):
    label = email.get("id") or email.get("name") or f"email_{idx}"
    label = re.sub(r"[^a-zA-Z0-9_-]", "_", str(label).lower())
    email_xml = f"<email>\nSubject: {email['subject']}\n\n{email['body']}\n</email>"

    print(f"=== Processing {label} ===")
    saved_runs = []

    for i in range(1, 4):
        try:
            raw_text, usage, block_types = get_completion(email_xml)
            parsed_data = parse_and_validate(raw_text)
            saved_runs.append(parsed_data)

            print(
                f"Run {i} | Blocks: {block_types} | "
                f"Tokens -> Input: {usage['input_tokens']}, Output: {usage['output_tokens']}"
            )
            if "sam" in label or "drift" in email["body"].lower():
                print(f"Raw text (Sam): {raw_text}")

            file_path = output_dir / f"{label}_run_{i}.json"
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(parsed_data, f, indent=2)

        except Exception as e:
            err_msg = f"{label} Run {i} failed: {e}"
            print(f"ERROR: {err_msg}")
            errors.append(err_msg)

    if len(saved_runs) == 3:
        all_identical = all(run == saved_runs[0] for run in saved_runs)
        print(f"All 3 runs identical for {label}: {all_identical}\n")

if errors:
    print("\nCompleted with errors:")
    for err in errors:
        print(f"- {err}")
else:
    print("\nAll emails processed and validated cleanly.")
