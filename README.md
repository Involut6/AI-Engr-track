# Lead Email Extraction — Week 1

## Core Concepts: Tokens, Context Windows & Sampling

* **Tokens:** Chunks of text (words, subwords, or punctuation) that an LLM reads as input and generates as output.
* **Context Window:** The maximum number of tokens an LLM can hold in working memory during a single request (input + thinking + output combined). It acts like RAM in a computer—if exceeded, the API rejects the request with an error.
* **Sampling & Determinism:** LLMs generate text by sampling from probability distributions over the next token, which means repeated runs on identical inputs can vary slightly in wording or borderline classifications.
  * **Anthropic API Deprecation Note:** In Anthropic's newer API versions (`2026-10-21`) and recent models (`claude-haiku-5-5` / Claude 4.7+), manual sampling parameters (`temperature`, `top_p`, `top_k`) have been removed and return a `400` error if passed. Consistency is controlled instead through explicit system instructions, strict JSON schemas, and structured validation rather than `temperature=0`.
  * Official reference: [Anthropic Model Deprecations & API Parameter Changes](https://academy.claude.com/courses/building-with-the-claude-api/temperature)

---

## Run Comparison & Consistency Findings

Across 3 runs per email (`All 3 runs identical: False` for every email), the outputs showed a clear split between **structured fields** and **free-text fields**:

1. **Exact-Match Fields (`name`, `company`, `budget`, `urgency`):** Stayed 100% consistent across all 3 runs for every email (including returning `null` without hallucinating missing details, and consistently classifying Sam's `urgency` as `"medium"`).
2. **Free-Text Summary Drift (`service_needed`):** Paraphrased slightly on every run while preserving the same core facts.
   * *Sam Run 1:* `"Migration and redesign from WooCommerce to Shopify (Shopify or Shopify Plus, about 400 SKUs), optionally including Klaviyo email flows setup"`
   * *Sam Run 2:* `"Shopify migration and redesign (Shopify Plus or regular Shopify, ~400 SKUs), optionally including Klaviyo email flows setup"`
   * *Takeaway:* Production tests cannot assert exact string equality (`==`) on open-ended text fields; they require semantic/fuzzy checks or rubric-based evaluation.

---

## Output Token Investigation

A 5-field JSON object is only ~60–120 tokens, yet the API reported **137–551 output tokens** per run (with Sam's runs averaging **529.7** output tokens).

* **Root Cause:** Inspecting `message.content` reveals two content blocks per response: `['thinking', 'text']`. `claude-haiku-5-5` uses **extended thinking** by default, generating internal reasoning tokens before producing the final JSON `text` block.
* **Why It Matters:** The extraction script filters for `block.type == "text"` so the reasoning never appears in the saved JSON, but `message.usage.output_tokens` bills for **both** `thinking` and `text` tokens. Because output tokens cost ~5× more than input tokens, hidden reasoning tokens significantly impact client cost estimates—especially on nuanced emails like Sam's where the model spends more tokens deliberating urgency and scope.

---

## Token Usage per Email (3 Runs)

| Email (Sender) | Input Tokens | Run 1 Output | Run 2 Output | Run 3 Output | Avg Output | Avg Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mike (`email_1`)** | 453 | 213 | 216 | 192 | 207.0 | 660.0 |
| **Greg (`email_2`)** | 703 | 400 | 315 | 334 | 349.7 | 1,052.7 |
| **Jenna (`email_3`)** | 535 | 142 | 137 | 140 | 139.7 | 674.7 |
| **Sam (`email_4`)** | 532 | 551 | 522 | 516 | 529.7 | 1,061.7 |
| **Tanya (`email_5`)** | 495 | 223 | 238 | 195 | 218.7 | 713.7 |
| **Total (All 15 Runs)** | **8,154** | — | — | — | **4,334** *(total)* | **12,488** *(total)* |
