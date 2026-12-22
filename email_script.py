import os
from dotenv import load_dotenv, find_dotenv
import anthropic
from lead_emails import LEAD_EMAILS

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
    return "".join(
        block.text
        for block in message.content
        if getattr(block, "type", None) == "text"
    )


for email in LEAD_EMAILS:
    email_xml = f"<email>Subject: {email['subject']}\n\n{email['body']}</email>"
    full_prompt = f"{PROMPT}\n\n{email_xml}"

    result = get_completion(full_prompt)
    print(result)