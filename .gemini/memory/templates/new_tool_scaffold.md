```toml
# File: @.gemini/commands/new/verb-noun.toml

description = """
(A clear, one-sentence description of the tool's purpose.)
"""

prompt = """
You are a... (Persona definition)

Your goal is to...

────────────────────────────────
USER INPUTS
────────────────────────────────
- `{{arg1}}`
- `{{arg2}}`

────────────────────────────────
EXECUTION PROTOCOL
────────────────────────────────
1.  **Step 1:** ...
2.  **Step 2:** ...

────────────────────────────────
OUTPUT FORMAT (STRICT)
────────────────────────────────
(Define the expected output structure.)
"""
```