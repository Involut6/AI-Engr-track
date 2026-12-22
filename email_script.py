import os
from dotenv import load_dotenv, find_dotenv
import anthropic
from lead_emails import LEAD_EMAILS
import json
import re
from pathlib import Path


# Searches parent directories for the .env file and loads it
load_dotenv(".env.local")

API_KEY = os.getenv("CLAUDE_API_KEY")
MODEL_NAME = "claude-haiku-5-5"

client = anthropic.Anthropic(api_key=API_KEY)


KEYS = {
    "name": "string or null",
    "company": "string or null",
    "budget": "string or null",
    "service_needed": "string or null",
    "urgency": '"low", "medium", or "high"',
}

RULES = """
Rules:
- Use only information stated in the email. If a field is not stated, use null. Never guess.
- budget: copy as written (e.g. "$5k–8k"); null if not mentioned.
- urgency: "high" = deadline within 2 weeks or words like "urgent/ASAP";
  "medium" = timeline within ~2 months; "low" = no timeline or exploratory.
"""

OUTPUT_FORMATTING = f"Return ONLY a JSON object, no other text, with exactly these keys: {KEYS}"

TASK_CONTEXT = "You are a sales manager. You extract lead details from inbout sales emails."

TASK_DESCRIPTION = "Extract the lead details from the inbound emails."

PROMPT = ""

if TASK_CONTEXT:
    PROMPT += f"""{TASK_CONTEXT}"""

if TASK_DESCRIPTION:
    PROMPT += f"""\n\n{TASK_DESCRIPTION}"""

if OUTPUT_FORMATTING:
    PROMPT += f"""\n\n{OUTPUT_FORMATTING}"""

def get_completion(prompt: str):
    message = client.messages.create(
        model=MODEL_NAME,
        max_tokens=2000,
        system=RULES,
        messages=[
          {"role": "user", "content": prompt},
        ]
    )
    usage = {
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens
    }
    return "".join(
        block.text
        for block in message.content
        if getattr(block, "type", None) == "text"
    ), usage

ALLOWED_URGENCY = {"low", "medium", "high"}

def parse_and_validate(raw_output: str) -> dict:
    # Remove ```json ... ``` or ``` ... ``` wrappers if present
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_output.strip())
    
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON: {e}\nRaw output: {raw_output}")

    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object, got {type(data).__name__}")

    if set(data.keys()) != KEYS.keys():
        raise ValueError(f"Key mismatch. Expected {KEYS.keys()}, got {set(data.keys())}")

    if data["urgency"] not in ALLOWED_URGENCY:
        raise ValueError(f"Invalid urgency '{data['urgency']}'. Must be one of {ALLOWED_URGENCY}")

    return data


output_dir = Path("outputs")
output_dir.mkdir(exist_ok=True)

runs = []

for email in LEAD_EMAILS:
    email_xml = f"<email>Subject: {email['subject']}\n\n{email['body']}</email>"
    full_prompt = f"{PROMPT}\n\n{email_xml}"

    result, usage = get_completion(full_prompt)

    for i in range(1, 4):
        result, usage = get_completion(full_prompt)
        parsed_data = parse_and_validate(result)
        runs.append(parsed_data)
    
        print(f"Run {i} | Tokens -> Input: {usage['input_tokens']}, Output: {usage['output_tokens']}")
        print(f"Result: {parsed_data}\n")
    
        file_path = output_dir / f"run_{i}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(parsed_data, f, indent=2)


# Verify programmatically if all 3 saved files are identical
saved_runs = [
    json.loads((output_dir / f"run_{i}.json").read_text(encoding="utf-8"))
    for i in range(1, 4)
]

all_identical = all(run == saved_runs[0] for run in saved_runs)
print(f"All 3 runs identical: {all_identical}")



