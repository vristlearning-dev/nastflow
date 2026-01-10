# Git Tool Enhancement Ideas (Future Implementation)

This document outlines proposals to make the Gemini CLI Git Command Suite more robust, proactive, and "expert-like."

---

## Proposal 1: The Proactive "Git Doctor" (`/git:diagnose`)

**Pain Point:** A user might not know when or what to check. They have to remember to run the right analysis tools.

**Proposed Solution:** Create a single, proactive "health check" command that a user can run at any time.

-   **Command:** `/git:diagnose`
-   **What it would do:**
    1.  **Analyzes Working State:** Checks `git status`. If there are uncommitted changes, it recommends running the **Atomic Commit Workflow** (`/git:auto-group-commit`).
    2.  **Checks Branch Health:** Runs a quick version of `/git:branch-analyze` to see if the current branch is stale (far behind the integration branch) and warns the user.
    3.  **Finds Pending Work:** Detects if there are pending commit drafts in `.gemini/git-commits/` and reminds the user to run `/git:execute-pending-commits`. It would do the same for pending stash approvals.
    4.  **Validates Configuration:** Runs a quick check on `git-common-config.yaml` to ensure the core settings are valid.

**Value:** This command would act like a real expert, tapping the user on the shoulder and saying, "Here's the current situation, and here's what you should probably do next."

---

## Proposal 2: Interactive Remediation (`/git:fix`)

**Pain Point:** The current analysis tools are great at *finding* problems (like scope contamination in `/git:branch-track`) but only *suggest* the `git` commands to fix them. The user still has to copy, paste, and execute the fix.

**Proposed Solution:** Create a "fix-it" tool that can automatically resolve issues found by the analysis commands.

-   **Command:** `/git:fix --issue=<issue_code>`
-   **How it would work:**
    1.  Analysis tools like `/git:branch-track` would be updated to tag the problems they find with a unique ID (e.g., `CONTAM-001`).
    2.  The output would then include an actionable suggestion: "I found 3 contaminated files. To fix this, run: `/git:fix --issue=CONTAM-001`".
    3.  The `/git:fix` command would be pre-programmed to understand what `CONTAM-001` means (e.g., "run `git rm --cached` on these specific files") and execute the remediation, with a dry-run mode for safety.

**Value:** This closes the loop between analysis and remediation, creating a seamless "find and fix" experience that feels truly expert and automated.

---

## Proposal 3: Semantic Diff Summaries

**Pain Point:** When generating a commit message, even an intelligent agent has to infer the *meaning* of the code changes from a `git diff`. This can sometimes miss the high-level story.

**Proposed Solution:** Enhance the `/git:atomic-commit-gen` tool (or create a new subroutine) to perform a "semantic diff analysis."

-   **How it would work:** Instead of just reading the `diff` to see lines added/removed, it would feed the diff into a powerful language model with a specialized prompt like:
    > "You are an expert code reviewer. Based on the following diff, provide a high-level, semantic summary of the changes. For example: 'This change refactors the `UserService` to use dependency injection and adds a new `deleteUser` method that handles cascading deletes.'"
-   The rich, semantic summary would then be used as the primary input for composing the final commit message body.

**Value:** This would dramatically improve the quality and context of the auto-generated commit messages, elevating them from "good" to "expert-level." The commit history would become a genuinely useful source of architectural documentation.
