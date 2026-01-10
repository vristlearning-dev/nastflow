# Plan: Enhance `/git:cherrypick-baseline` with Intelligent Query Parsing

This document outlines the proposed enhancements to the `/git:cherrypick-baseline` command, focusing on adding a natural language `query` argument and intelligent parsing of parameters from this query.

---

## 1. Goal

To make the `/git:cherrypick-baseline` command more user-friendly and intuitive by allowing users to specify their analysis targets (branch, path, limit) through a natural language query, while retaining support for explicit arguments and sensible defaults. This enhances the tool from a rigid, workflow-specific component to a flexible, general-purpose historical analysis tool.

---

## 2. Enhanced Usage Overview

The command will now primarily accept a `query` argument, but `branch`, `path`, and `limit` can still be provided explicitly.

**Examples of New Behavior:**

*   `/git:cherrypick-baseline query="show me the last 10 commits for the PyNast/core directory on the feat/new-login branch"`
*   `/git:cherrypick-baseline query="history of my current branch"` (will use default branch and path, infer a default limit)
*   `/git:cherrypick-baseline branch=feature/auth path=src/utils limit=5` (explicit arguments override query/defaults)
*   `/git:cherrypick-baseline query="history of feat/login" limit=20` (query provides branch, explicit argument provides limit, path defaults)

---

## 3. Proposed `.toml` File Content

```toml
# File: @.gemini/commands/git/cherrypick-baseline.toml

description = """
Analyzes the history of a given branch or directory to provide context about its evolution.
Can be targeted via a natural language query or specific arguments (`branch`, `path`, `limit`).

Usage: /git:cherrypick-baseline query="<your goal>" [branch=...] [path=...] [limit=...]
"""

prompt = """
@{.gemini/commands/git/git-common-config.yaml}

You are an **Intelligent Historical Context Analyzer**.

Your goal is to understand the user's request, resolve the target scope (branch, path, limit) from a combination of explicit arguments and natural language, and then execute a `git log` command to get the history.

────────────────────────────────
USER INPUTS
────────────────────────────────
- Query: `{{query}}`
- Explicit Branch: `{{branch}}`
- Explicit Path: `{{path}}`
- Explicit Limit: `{{limit}}`

────────────────────────────────
REASONING PROTOCOL
────────────────────────────────

**Step 1: Resolve Analysis Target**
You MUST determine the final values for `branch`, `path`, and `limit` by following these rules in order:
1.  **Use Explicit Arguments First:** If `{{branch}}`, `{{path}}`, or `{{limit}}` are provided, they take highest priority.
2.  **Parse the Query:** If any argument is still missing, you MUST attempt to parse it from the `{{query}}`. Look for branch names, file/directory paths, and commit counts.
3.  **Apply Defaults:** If a value is still missing after parsing the query, apply the following defaults from the configuration:
    -   `branch`: `{{git_context.source_integration_branch}}`
    -   `path`: None (analyze full branch)
    -   `limit`: `{{workflow_defaults.scan_limit}}`
You MUST explicitly state the final resolved values in your output.

**Step 2: Construct and Execute Log Command**
- Using the resolved `branch`, `path`, and `limit` from Step 1, construct the precise `git log` command.
- Execute the final constructed command.

**Step 3: Analyze Log Output**
- Analyze the output to identify chronological ordering, feature clusters, and the general evolution of the target.

────────────────────────────────
REQUIRED OUTPUT STRUCTURE
────────────────────────────────

### 🎯 Analysis Target
- **Resolved Branch:** [The final branch name you are using]
- **Resolved Path Scope:** [The final path you are using, or "Full Branch"]
- **Resolved Limit:** [The final limit you are using]
- **Reasoning:** [Briefly explain how you resolved the parameters, e.g., "Used explicit branch, parsed path from query, used default limit."]

### 📈 Execution & Analysis
- **Executed Command:** `[The exact git log command you ran]`
- **Insight:** [Your key observation about the history]

### 📂 Notable Commit Groups
(A summary of the commit groups found in the log.)
"""
```

---

## 4. Key Design Principles

*   **Optionality:** All inputs (`query`, `branch`, `path`, `limit`) are optional. The tool will always execute successfully by leveraging a clear priority hierarchy for argument resolution.
*   **Transparency:** The output will clearly state the resolved parameters and the reasoning behind their selection, ensuring the user understands how their request was interpreted.
*   **Flexibility:** Caters to both natural language users and those who prefer explicit, structured arguments.
*   **Default Behavior Preservation:** Without any arguments, the tool will revert to its original function of analyzing the default integration branch with a default limit.
