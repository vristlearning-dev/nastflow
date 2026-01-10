# Gemini CLI: The Complete Git Command Suite Guide

**Version: 2.0**
**Last Updated:** 2025-12-25

Welcome to the definitive developer documentation for the Gemini CLI's advanced Git Command Suite. These powerful, autonomous tools provide an opinionated and highly structured framework for managing complex Git workflows, ensuring architectural consistency, detailed commit histories, and safe release management.

This guide is intended for developers who will use this suite for day-to-day version control. It provides in-depth tutorials for the primary workflows and explains the core architectural principles embedded in the tools.

---

## 1. Core Philosophy & The Central Configuration

To use the Git Command Suite effectively, you must understand its core principle: **configuration is authoritative**. All tools operate under a single source of truth defined in:

**`@.gemini/commands/git/git-common-config.yaml`**

This file dictates:
-   **Architectural Scopes:** It maps every file path to a logical domain (e.g., `Core`, `UI_UX`, `Backend_App`).
-   **Branch Definitions:** It defines which branches are for active development, which are protected, and which should be ignored.
-   **Commit Conventions:** It sets the rules for versioning, types, and scopes in commit messages.

The tools in this suite are not just aliases; they are intelligent agents that read this configuration to enforce architectural rules, ensure safety, and automate complex processes.

---

## 2. In-Depth Workflow Tutorials

This section provides a step-by-step guide for the three primary workflows supported by the suite.

### 2.1. The Atomic Commit Workflow: From Chaos to Clarity

This is the most common workflow. It guides you from a "messy" working directory with many unstaged changes to a series of clean, architecturally-sound, atomic commits.

**Diagram of the Workflow:**

```mermaid
graph TD
    A[Start: Messy Working Directory] --> B{Run /git:auto-group-commit};
    B --> C[Agent analyzes 'git status' & groups files by Scope];
    C --> D{Run /git:atomic-commit-gen};
    D --> E[Agent fuses diff with Chat Context to create rich message drafts];
    E --> F[Drafts saved to '.gemini/git-commits/'];
    F --> G{Run /git:execute-pending-commits};
    G --> H[Agent sorts drafts by priority, then runs 'git add' & 'git commit'];
    H --> I[Finish: Clean working directory, atomic commits on branch];
```

**Workflow Commands:**

#### 1. `/git:auto-group-commit`
-   **Purpose:** Analyzes `git status` and groups all changed files by their architectural domain as defined in the central config.
-   **Action:** Run this command when you have finished making changes and are ready to plan your commits.
-   **Output:** The agent presents a clear plan, showing which files have been grouped together under scopes like "Core," "UI/UX," etc., and proposes a high-level commit message for each group. This is your chance to review the plan.

#### 2. `/git:atomic-commit-gen`
-   **Purpose:** Generates detailed, structured, and context-rich draft commit artifacts.
-   **Action:** Run this after `/git:auto-group-commit` to create the actual commit messages.
-   **How it Works:** This is the "intelligent author." It takes the file groups, runs `git diff` to see the technical changes, and analyzes the recent chat history to understand the *intent*. It "fuses" this context to write a comprehensive commit message and saves it as a `.txt` file in `.gemini/git-commits/`.
-   **Prohibition:** This command **NEVER** executes `git add` or `git commit`. It only generates draft files.

#### 3. `/git:execute-pending-commits`
-   **Purpose:** Safely executes the commit drafts created by `/git:atomic-commit-gen`.
-   **Action:** Run this as the final step to apply the commits.
-   **How it Works:** The agent reads all pending drafts, **sorts them by architectural priority** (ensuring `Core` changes are committed before `UI` changes), and then iterates through them, running `git add` and `git commit`.
-   **Safety Feature:** Use `/git:execute-pending-commits dry_run=true` to see exactly what the agent *would* do without modifying your Git history.
-   **Error Handling:** If any `git commit` command fails (e.g., a pre-commit hook fails), the entire sequence **HALTS** immediately to allow you to fix the issue.

---

### 2.2. The Safe Stash Workflow: Stash with Confidence

This workflow prevents accidental loss of work by introducing a verification step before running `git stash`.

**Diagram of the Workflow:**

```mermaid
graph TD
    A[Start: Uncommitted Changes] --> B{Run /git:stash-dry};
    B --> C[Agent analyzes staged, unstaged, and untracked files];
    C --> D[Agent provides a detailed report and readiness score];
    D --> E{Approve?};
    E -- Yes --> F[Approval artifact created];
    E -- No --> G[End];
    F --> H{Run /git:stash-exec};
    H --> I[Agent verifies artifact and executes 'git stash'];
    I --> J[Finish: Clean working directory, changes are safely stashed];
```

**Workflow Commands:**

#### 1. `/git:stash-dry`
-   **Purpose:** A strict dry-run analyzer for `git stash`. It performs **NO** state mutation.
-   **Action:** Run this before stashing to understand exactly what will be included.
-   **How it Works:** It inspects your working tree, classifies all changes (staged, unstaged, untracked), and generates a detailed report. It simulates the `git stash` command that *would* be run and provides a "readiness score." If the operation is deemed safe (score >= 8), it creates an approval artifact.

#### 2. `/git:stash-exec`
-   **Purpose:** Executes `git stash` *only if* a clean dry-run approval artifact exists.
-   **Action:** Run this to safely execute the stash.
-   **How it Works:** This is a guarded executor. It first looks for the approval artifact from `/git:stash-dry`. If the artifact is missing, stale, or the working tree has changed, it will **refuse to run**. If validation passes, it executes the exact `git stash` command from the approval and then deletes the artifact to prevent reuse.

---

### 2.3. The Branch Health & Release Workflow

This is a suite of advanced, **read-only** analysis tools for assessing branch quality and automating the complex process of releasing code from a mixed-feature branch.

#### Standalone Analysis Tools

These commands can be run at any time to assess the quality of a branch.

-   `/git:branch-analyze`: Provides a comprehensive health and architectural correctness report for any given branch. It checks for drift from the main branch, commit health, and "scope contamination" (files that don't belong).
-   `/git:branch-track`: A more focused tool that analyzes and compares the *structure* of the Git tree between branches. It is excellent at finding exactly which files have been added, removed, or are tracked outside of the branch's defined architectural scope.

#### The Automated Cherry-Pick Release Workflow

This workflow solves the problem of a long-lived integration branch (e.g., `feat/doc_crud`) that contains a mix of commits intended for different, cleaner feature branches. The entire workflow is **read-only** and orchestrated by a single command.

-   **Primary Command:** `/git:cherrypick-release-router`
-   **Action:** Run this single command to kick off the entire autonomous analysis pipeline.
-   **How it Works:** The router is a "meta-command" that executes a series of other tools in sequence, feeding the output of one into the next. No human confirmation is required.
    1.  **Baseline (`/git:cherrypick-baseline`):** Establishes the commit history of the source branch.
    2.  **Scan (`/git:cherrypick-scan`):** Uses `git log --cherry` to find "missing" commits on each target branch.
    3.  **Graph (`/git:cherrypick-graph`):** Builds a hypothesis graph of where each commit should be routed.
    4.  **Verify (`/git:verify-cherrypick`):** Performs a content-level `git diff` to confirm if a cherry-pick is truly necessary, eliminating false positives.
    5.  **Audit (`/git:auto-cherrypick-audit`):** Consolidates all findings into a final, human-readable report.
-   **Output:** The router produces a single, comprehensive report containing a **Verified Cherry-Pick Plan**, a list of ready-to-use `git cherry-pick` commands, and a list of risks for commits that may require manual intervention.

---

## 3. Commit Message Format

The `/git:atomic-commit-gen` command enforces the following strict format to ensure all commits are detailed, context-rich, and machine-parsable. This format is defined in `git-common-config.yaml`.

### Structure

```
[version: vX.Y.Z.XX] type(scope): subject

This optional preamble provides a high-level summary of the goal, often derived from chat history. It explains the "why" in one or two sentences.

* **Category Header 1**

  * A specific change that was made.
    * **Rationale**: *Why* was this specific change necessary?
    * **Impact**: *What* does this change fix, improve, or enable?
    * **Technical**: Key functions, classes, or APIs involved.

* **Category Header 2**

  * Another specific change.
    * **Safety**: e.g., "Added a confirmation dialog before dispatching the network request."
```
