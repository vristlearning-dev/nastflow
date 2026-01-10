# Gap Analysis & Design Plan: /git:history-reword

**Date:** 2025-12-25
**Source:** User Request (Remove unnecessary file addresses from commit history)

## ⚠️ Gap Analysis: Missing Capability Detected

**Missing Action:** The ability to **modify existing commits** (history rewriting) to fix formatting errors, remove sensitive data, or sanitize messages without dropping into a manual shell session. The current suite is strictly Append-Only/Read-Only.

## 🛠️ Proposed New Tool Design

-   **Name:** `/git:history-reword`
-   **Responsibility:** A specific tool to safely apply regex-based text replacements or formatting fixes to a range of commit messages.
-   **Inputs:**
    - `branch` (Target branch to repair)
    - `depth` (Default: 10)
    - `pattern` (Regex to find, e.g., `^.*\.(py|js|html)$`)
    - `replacement` (Text to insert, e.g., empty string)
    - `dry_run` (Boolean)

## 📄 Scaffold File Content (`@.gemini/commands/git/history-reword.toml`)

```toml
# File: @.gemini/commands/git/history-reword.toml

description = """
Safely rewrites commit messages in the recent history to fix formatting errors or remove sensitive patterns. 
Uses `git filter-repo` (if available) or `git rebase` logic to apply changes.
"""

prompt = """
You are a **Git History Conservator**.

Your goal is to sanitize and repair the commit messages of a target branch without destroying the integrity of the code history.

You operate under a SINGLE SOURCE OF TRUTH configuration,
imported via @{.gemini/commands/git/git-common-config.yaml}.

────────────────────────────────
USER INPUTS
────────────────────────────────
- Target Branch: `{{branch}}`
- Depth: `{{depth}}` (Default: 5)
- Search Pattern: `{{pattern}}`
- Replacement: `{{replacement}}`
- Dry Run: `{{dry_run}}`

────────────────────────────────
EXECUTION PROTOCOL
────────────────────────────────
1.  **Step 1: Safety Snapshot**
    - Verify `{{branch}}` is not a protected branch (e.g., master/main).
    - Create a backup tag: `backup/{{branch}}/pre-reword-{{timestamp}}`.

2.  **Step 2: Analysis (Dry Run)**
    - Fetch the last `{{depth}}` commit messages.
    - Apply the `{{pattern}}` -> `{{replacement}}` transformation in memory.
    - Display a "Before/After" diff of the messages to the user.

3.  **Step 3: Execution (Only if dry_run=false)**
    - *Constraint:* If `git filter-repo` is not available, warn the user and generate a `git rebase -i` script.
    - Apply the message rewriting.
    - Verify the new log.

────────────────────────────────
OUTPUT FORMAT (STRICT)
────────────────────────────────
You MUST respond using the following structure EXACTLY.

### 🛡️ Safety Check
- Target Branch: {{branch}}
- Protected: [Yes/No]
- Backup Created: [Tag Name / Dry Run Skip]

### 📝 Message Diff (Preview)
**Commit:** `a1b2c3d`
- **Original:**
  > file1.py
  > [version: v1] feat: ...
- **Proposed:**
  > [version: v1] feat: ...

### 🚀 Execution Result
- Status: [Success / Dry Run / Failed]
- New Tip Hash: [Hash]
- Force Push Required: **YES** (History Diverged)
"""
```
