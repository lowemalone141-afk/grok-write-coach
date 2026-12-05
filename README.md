# Grok Write Coach

An English writing assistant that runs in your browser. Paste a draft, pick a tone (**formal**, **casual**,
**persuasive** or keep your own) and get an improved version where every single change is highlighted
inline and explained: grammar, spelling, punctuation, clarity, word choice, conciseness and tone.

Built with the **xAI Grok API**.

## Features

- **Inline diff view**: removed text in red, new text in green; hover a change to read why it was made.
- **An explanation for every change**, tagged by type (`grammar`, `spelling`, `punctuation`, `clarity`, `word choice`, `tone`, `conciseness`).
- **Tone control**
  - *Formal*: business emails, cover letters, academic writing.
  - *Casual*: texts, social posts, friendly email.
  - *Persuasive*: pitches, sales copy, op-eds – stronger verbs and a clear call to action, without invented claims.
  - *Keep*: just fix errors and tighten the writing.
- **Hallucination guard**: every suggested edit is located in your original text; edits that don't match an exact snippet are dropped, overlapping edits are resolved, and repeated phrases are matched left to right.
- **Fallback**: if the model forgets the full corrected text, it is rebuilt locally from the validated edits.
- **US English** spelling and conventions.
- **Small and self-hostable**: FastAPI backend + one static HTML/JS page, no build step.
- **JSON API** (`POST /api/review`) you can call from other tools.

## Quick start

```bash
git clone https://github.com/lowemalone141-afk/grok-write-coach.git
cd grok-write-coach
python -m venv .venv && source .venv/bin/activate
pip install -e .
export XAI_API_KEY="your-xai-api-key"
write-coach            # http://127.0.0.1:8000
```

## Usage example

```bash
curl -s http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"text": "i was wondering if you have any openings next week, my back has been hurting since monday and its not getting better.", "tone": "formal"}'
```

Example response (shortened; the edits and explanations are written by the model and will vary):

```json
{
  "corrected": "I was wondering whether you have any openings next week. My back has been hurting since Monday, and it is not getting better.",
  "tone": "formal",
  "changes": [
    {"original": "i was", "replacement": "I was", "type": "grammar",
     "explanation": "The pronoun \"I\" is always capitalized.", "start": 0, "end": 5},
    {"original": "if you have any openings next week, my back", "replacement": "whether you have any openings next week. My back",
     "type": "punctuation", "explanation": "A comma splice joins two independent clauses; use a period.", "start": 16, "end": 59},
    {"original": "its not", "replacement": "it is not", "type": "tone",
     "explanation": "Formal writing avoids contractions, and \"its\" needs to be \"it's\" or \"it is\".", "start": 94, "end": 101}
  ],
  "stats": {"grammar": 1, "punctuation": 1, "tone": 1}
}
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `XAI_API_KEY` | – (required) | Your xAI API key. Only read from the environment, never stored. |
| `GROK_MODEL` | `grok-4` | Grok model used for the review. |
| `XAI_BASE_URL` | `https://api.x.ai/v1` | API base URL (OpenAI-compatible). |

`write-coach --host 0.0.0.0 --port 8080` changes where the server listens. Maximum input is 8,000 characters.

## Running tests

Tests use a mocked HTTP transport, so no API key or network is needed:

```bash
pip install -e ".[dev]"
pytest -q
```

## License

MIT © 2026 Lowe Malone
