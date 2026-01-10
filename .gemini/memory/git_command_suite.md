# Gemini CLI: The Complete Git Command Suite Guide

**Version: 2.0**
**Last Updated:** 2025-12-25

Welcome to the definitive developer documentation for the Gemini CLI's advanced Git Command Suite. These powerful, autonomous tools provide an opinionated and highly structured framework for managing complex Git workflows, ensuring architectural consistency, detailed commit histories, and safe release management.

This guide is intended for developers who will use this suite for day-to-day version control. It provides in-depth tutorials for the primary workflows, a detailed command-by-command reference, and an explanation of the core architectural principles embedded in the tools.

---

## 1. Core Philosophy & Design Principles

To use the Git Command Suite effectively, it's essential to understand the philosophy behind its design. These tools are more than just aliases for `git` commands; they form a system that enforces best practices.

### Principle 1: The Single Source of Truth (`git-common-config.yaml`)

The foundation of the suite is its awareness of your project's architecture, which is now authoritatively defined in a single configuration file:
**`@{.gemini/commands/git/git-common-config.yaml}`**

- **Benefit:** This centralized approach ensures all tools operate under the same rules, creating a consistent, readable, and meaningful `git log`. The architecture can evolve by editing one file.
- **Implementation:** The file's `scope_registry` maps file paths to architectural domains. The tools are now designed to read this file directly. See **[The Central Configuration](#4-the-central-configuration)** section for more details.

### Principle 2: Autonomous, Non-Destructive Analysis

The suite is designed for safety and automation. Most commands are **read-only** and do not modify your Git state. They analyze the repository, gather context, and present a plan or report for your review.

- **Benefit:** You can run complex analysis workflows (like release routing) with confidence, knowing that no changes will be made to your branches until an explicit, state-modifying command is issued.
- **Implementation:** Commands like `/git:cherrypick-scan` and `/git:verify-cherrypick` use non-destructive `git` commands (`git log`, `git diff`). Only a command like `/git:execute-pending-commits` will actually perform `git add` and `git commit`, and it even includes a `dry_run` mode for extra safety.

### Principle 3: Context-Rich History

The suite aims to solve the problem of vague or unhelpful commit messages. The `/git:atomic-commit-gen` command is a core part of this, acting as an intelligent author.

- **Benefit:** Commit messages become valuable artifacts that explain not just *what* changed, but *why*.
- **Implementation:** The agent fuses technical `git diff` output with the **recent chat history** to understand the user's intent. It then composes a detailed, structured commit message that captures this high-level "why," providing invaluable context for future developers. The required format is detailed under the **[Commit Message Format](#5-commit-message-format)** section.

---

## 2. In-Depth Workflow Tutorials

This section provides a step-by-step guide for the two primary workflows supported by the suite.

### 2.1. The Atomic Commit Workflow: From Chaos to Clarity

This is the most common workflow you will use. It guides you from a "messy" working directory with many unstaged changes to a series of clean, architecturally-sound, atomic commits.

**Diagram of the Workflow:**

```mermaid
graph TD
    A[Start: Messy Working Directory] --> B{Run /git:auto-group-commit};
    B --> C[Agent analyzes 'git status'];
    C --> D[Agent groups files using `scope_registry` from YAML];
    D --> E{Run /git:atomic-commit-gen};
    E --> F[Agent diffs each file group];
    F --> G[Agent fuses diff with Chat Context to create rich message];
    G --> H[Agent saves commit drafts to '.gemini/git-commits/'];
    H --> I{Run /git:execute-pending-commits};
    I --> J[Agent sorts drafts by priority from YAML];
    J --> K[Agent runs 'git add' and 'git commit' for each draft];
    K --> L[Finish: Clean working directory, atomic commits on branch];
```

**Step-by-Step Guide:**

1.  **Goal:** You have just completed a series of changes across multiple files and want to commit them in a structured way.

2.  **Action: Group the Changes**
    - **Command:** `/git:auto-group-commit`
    - **What Happens:** The agent identifies every changed file and sorts them into buckets based on the `scope_registry` in `git-common-config.yaml`.
  - **Expected Output:** The agent will present a clear plan in a series of tables. It will show you which files have been grouped together under scopes like "Core," "UI/UX," etc., and will propose a high-level commit message for each group. This is your chance to review the plan before any drafts are created.

3.  **Action: Generate Detailed Commit Drafts**
    - **Command:** `/git:atomic-commit-gen`
    - **What Happens:** The agent analyzes the file groups, fuses the `git diff` with your chat history, and composes a comprehensive message adhering to the `commit_conventions` in the YAML.
  - It runs `git diff` on the files within each scope to understand the technical changes.
        - It analyzes the recent chat history to understand the *intent* behind the changes.
        - It "fuses" this context to write a comprehensive, multi-section commit message that adheres to the project's strict format.
    - **Expected Output:** The agent will confirm that it has generated a set of `.txt` files (one for each scope) in the `.gemini/git-commits/` directory. Each file contains the list of files to be committed and the full, rich commit message.
4.  **Action: Execute the Commits**
    - **Command:** `/git:execute-pending-commits`
    - **What Happens:** The agent reads the drafts, sorts them using `architectural_sorting.priority_order` from the YAML, and then executes `git add` and `git commit` for each.
- It **sorts them by priority**, ensuring that foundational changes (like `Core`) are committed before the features that depend on them (like `UI`).
        - It then iterates through the sorted drafts, executing `git add` for the specified files and `git commit` with the specified message.
    - **Safety Feature:** You can use `/git:execute-pending-commits dry_run=true` to have the agent print out exactly what it *would* do without actually modifying your Git history.
    - **Expected Output:** The agent provides a final report table showing which scopes were successfully committed and their new commit hashes. Your working directory is now clean.

### 2.2. The Automated Cherry-Pick Release Workflow

This advanced workflow is designed for release management. It solves the problem of a long-lived integration branch that contains a mix of commits intended for different, cleaner feature branches. The entire workflow is **read-only** and orchestrated by a single command.

**Diagram of the Workflow:**

```mermaid
graph TD
    A[Start: Integration Branch from Config] --> B{Run /git:cherrypick-release-router};
    B --> C(Phase 1: /git:cherrypick-baseline);
    C --> D(Phase 2: /git:cherrypick-scan);
    D --> E(Phase 3: /git:cherrypick-graph);
    E --> F(Phase 4: /git:verify-cherrypick);
    F --> G(Phase 5: /git:auto-cherrypick-audit);
    G --> H[Finish: Verified Cherry-Pick Plan & Commands];

    subgraph "Target Branches from Config"
        direction LR
        T1[core]
        T2[ui_ux]
        T3[backend_app]
    end

    D -- Scans against --> T1;
    D -- Scans against --> T2;
    D -- Scans against --> T3;
    F -- Verifies against --> T1;
    F -- Verifies against --> T2;
    F -- Verifies against --> T3;
```

**Step-by-Step Guide:**

1.  **Goal:** You have an integration branch (`git_context.source_integration_branch`) with mixed of "Core," "UI," and "Analysis" commits. You want to "drain" this branch by moving its commits to the correct, clean, domain-specific branches before discarding it.
2.  **Action: Start the Autonomous Router**
    - **Command:** `/git:cherrypick-release-router scan_depth=20`
    - **What Happens:** This command kicks off a multi-stage, autonomous analysis. The agent uses `git-common-config.yaml` to determine the source and target branches for all sub-commands (`baseline`, `scan`, `graph`, `verify`, `audit`).
     **No human confirmation is required between steps.**
        1.  **Baseline:** It first establishes the commit history of the source branch (`feat/doc_crud`).
        2.  **Scan:** It then runs `git log --cherry` against each target branch to create an initial list of "missing" commits.
        3.  **Graph:** It builds a hypothesis graph, mapping candidate commits to their most likely target branches based on the architectural scopes.
        4.  **Verify:** This is the crucial step. It performs a content-level `git diff` for each hypothesis to eliminate false positives and confirm that a cherry-pick is truly necessary.
        5.  **Audit:** Finally, it consolidates all findings into a final, human-readable report.
- **Expected Output:** The command produces a single, comprehensive report containing:
        - A **Verbose Execution Log** detailing every step the agent took.
        - A **Release Health Matrix** summarizing the status of each target branch.
        - A **Verified Cherry-Pick Plan**, showing exactly which commits should be picked and to where.
        - A list of **Suggested Commands**, giving you the exact `git cherry-pick` commands to run manually.
        - A list of **Risks and Warnings**, highlighting any complex commits that might require manual intervention.


### 2.3. The Safe Stash Workflow: Stash with Confidence

This workflow prevents the accidental stashing of untracked files or the loss of work by introducing a mandatory, detailed verification step before any `git stash` command is ever run.

**Diagram of the Workflow:**

```mermaid
graph TD
    A[Start: Uncommitted Changes] --> B{Run /git:stash-dry};
    B --> C[Agent analyzes changes, consulting `file_system.ignored_paths`];
    C --> D[Agent provides a detailed report and readiness score];
    D --> E{Approve?};
    E -- Yes --> F[Approval artifact is created in '.git/'];
    E -- No --> G[End];
    F --> H{Run /git:stash-exec};
    H --> I[Agent verifies artifact, checks against `protected_branches`, and executes 'git stash'];
    I --> J[Finish: Clean working directory, changes are safely stashed];
```

**Step-by-Step Guide:**

1.  **Goal:** You have a mix of staged, unstaged, and untracked files, and you need to clean your working directory, but you want to be absolutely sure what will be included in the stash.

2.  **Action: Perform a Dry-Run Analysis**
    - **Command:** `/git:stash-dry`
    - **What Happens:** This command performs a **non-destructive** analysis of your repository. It inspects every change and classifies it (staged, unstaged, untracked, ignored), consulting `file_system.ignored_paths` from the config to help identify risky metadata directories.
    - **Expected Output:** It produces a detailed report showing exactly what a `git stash` command *would* do. It gives you a "readiness score" and highlights potential risks, such as a large number of untracked files. If the operation is deemed safe (score >= 8), the agent creates a temporary approval artifact in your `.git` directory. If it's unsafe, it will be **DENIED**, and no artifact will be created.

3.  **Action: Execute the Stash Safely**
    - **Command:** `/git:stash-exec`
    - **What Happens:** This is a guarded executor. It will first look for the approval artifact generated by `/git:stash-dry` and cross-references against `git_context.protected_branches` from the config.
        - If the artifact is missing, stale, or the repository state has changed since the dry run, the command will **ABORT** with a detailed explanation.
        - If the artifact is valid, the agent will execute the exact `git stash` command that was previewed in the dry run.
    - **Expected Output:** If successful, your changes will be safely stashed. The agent will then delete the approval artifact to prevent accidental reuse.

---

## 3. Detailed Command Reference

This section provides a complete reference for every command in the suite, updated to reflect the new config-driven reality.

### `/git:branch-analyze`
- **Summary:** Strict, policy-aware, analysis-only command to assess the health, architectural correctness, and risk of a Git branch.
- **Role in Workflow:** Standalone analysis tool for branch health checks.
- **Description:** This is a powerful read-only analysis agent. It inspects a target branch and compares it against the `source_integration_branch` defined in `git-common-config.yaml`. It assesses everything from commit history drift to "scope contamination" (files being modified outside of the branch's designated architectural domain). Its purpose is to give a comprehensive, risk-assessed report on a branch's quality before it is considered for merging.
- **Execution Protocol:**
    1.  **Validation:** Verifies the branch exists and checks it against `ignored_branches` and `protected_branches` lists in the config.
    2.  **Sequential Analysis:** Executes a series of `run_shell_command` calls in a strict order to gather facts about provenance, history, and the change surface.
    3.  **Artifact-Based Comparison:** Creates temporary snapshots of the file lists (`git ls-files`) for the target branch, the base branch, and the branch's allowed scope.
    4.  **Precise Set Comparison:** It then `diffs` these temporary files to find structural drift (files added/removed from tracking) and scope contamination (files tracked in the branch that fall outside its allowed paths).
    5.  **Architectural & Risk Assessment:** It maps all changed files to their owning domains, detects violations, and assigns a final risk level.
- **Prohibitions:** This command is strictly **ANALYSIS-ONLY**.
- **Output:** A detailed, multi-section report including branch identity, commit history, change surface, scope integrity audit, architectural alignment, a semantic summary of the work, and a final risk assessment.

### `/git:branch-track`
- **Summary:** Analysis-only tool for tracking and comparing the Git tree and tracked file structure between branches.
- **Role in Workflow:** Standalone analysis tool, more focused than `/git:branch-analyze`.
- **Description:** This command is a specialist. Its sole responsibility is to analyze and compare the **STRUCTURE** of the Git tree between branches, focusing only on the set of tracked files. It is used to answer questions like "What files were added or removed in this branch?" and "Are there any files tracked in this branch that don't belong to its architectural scope?".
- **Execution Protocol:**
    1.  **Generate Artifacts:** Creates temporary snapshots of the tracked file lists for the base branch, the target branch, and the target's allowed scope from the `scope_registry`.
    2.  **Compare Sets:** `diffs` the artifacts to find structural drift and contaminant files.
- **Output:** A concise report detailing **Tracked File Divergence** and a **Scope Integrity Audit**, with an actionable roadmap for purifying the branch.

### `/git:atomic-commit-gen`
- **Summary:** Generates detailed, structured, draft commit artifacts.
- **Role in Workflow:** Step 2 of the Atomic Commit Workflow.
- **Description:** This is the "intelligent author" of the suite. It takes file groups from `/git:auto-group-commit`, performs a deep analysis of the code changes (`git diff`), and fuses this with the high-level intent gathered from recent user chat history.
- **Execution Protocol:**
    1.  **Wipe Directory:** Clears `.gemini/git-commits/`.
    2.  **Global Scope Mapping:** Audits `git status` and assigns each file to an **Architectural Scope** using `scope_registry` and `architectural_sorting.priority_order` from the config.
    3.  **Context Fusion & Drafting:** It combines the technical diff with chat history to compose a message according to the `commit_conventions`.
    4.  **Save Artifact:** It saves the draft to `.gemini/git-commits/[scope_name].txt`.
- **Prohibitions:** This command will **NEVER** execute `git add`, `git commit`, or `git push`.
- **Output:** A confirmation report showing which artifacts were generated.

### `/git:auto-cherrypick-audit`
- **Summary:** Performs the final, consolidated audit for the cherry-pick workflow.
- **Role in Workflow:** Phase 5 (the final step) of the Automated Cherry-Pick Workflow.
- **Description:** This command consumes the outputs of all previous analysis steps and synthesizes them into the final, authoritative report. It is the capstone of the release routing process.
- **Execution Protocol:** It does not run `git` commands itself. Instead, it reads the data generated by the previous tools and produces the final report.
- **Output:** A detailed report containing the **Release Health Matrix**, the **Verified Cherry-Pick Plan**, **Suggested Commands**, and **Risks & Warnings**.

### `/git:auto-group-commit`
- **Summary:** Analyzes `git status` and groups changed files by architectural domain.
- **Role in Workflow:** Step 1 of the Atomic Commit Workflow.
- **Description:** This command acts as the "sorting hat" for your changes, imposing architectural order on a messy working directory.
- **Execution Protocol:** Runs `git status` and maps every file to a domain defined in the `scope_registry`.
- **Output:** A structured report of **Architectural Commit Groups**, which is the direct input for `/git:atomic-commit-gen`.

### `/git:cherrypick-baseline`
- **Summary:** Establishes the historical context of a branch.
- **Role in Workflow:** Phase 1 of the Automated Cherry-Pick Workflow.
- **Description:** This command runs `git log` on the `source_integration_branch` from the config to provide baseline context, identifying chronological order, version tags, and feature clusters.
- **Execution Protocol:** Executes `git log` in a sequential step.
- **Output:** A report containing the baseline summary and a list of notable commit groups.

### `/git:cherrypick-graph`
- **Summary:** Builds a hypothesis-level cherry-pick relationship graph.
- **Role in Workflow:** Phase 3 of the Automated Cherry-Pick Workflow.
- **Description:** This command acts as a detective. Using the `baseline` and `scan` results, it constructs a directed graph representing its best guess of where each commit should be routed, based on the `scope_registry`.
- **Execution Protocol:** This is a pure analysis step. No `git` commands are executed.
- **Output:** A report containing a **Candidate Commit Map**, an ASCII **Commit Graph**, and **Confidence Notes**.

### `/git:cherrypick-release-router`
- **Summary:** The main, autonomous control-plane for the entire cherry-pick workflow.
- **Role in Workflow:** Orchestrator for the Automated Cherry-Pick Workflow.
- **Description:** This "meta-command" autonomously executes the entire analysis pipeline (`baseline` -> `scan` -> `graph` -> `verify` -> `audit`), using the central config to define the source and target branches.
- **Execution Protocol:** Proceeds automatically through all five phases of the workflow.
- **Output:** A single, consolidated final report with the full audit, plan, and commands.

### `/git:cherrypick-scan`
- **Summary:** Scans a target branch to find missing commits from an integration branch.
- **Role in Workflow:** Phase 2 of the Automated Cherry-Pick Workflow.
- **Description:** This command uses `git log --cherry` to find commits from the `source_integration_branch` that are not "equivalent" to commits on a target branch.
- **Execution Protocol:** Executes `git log --cherry` in a sequential step.
- **Output:** A report for a single target branch, listing the **Candidate Commits** it is missing.

### `/git:execute-pending-commits`
- **Summary:** Safely executes the commit drafts created by `/git:atomic-commit-gen`.
- **Role in Workflow:** Step 3 (the final step) of the Atomic Commit Workflow.
- **Description:** This is the primary state-modifying command in the commit workflow. It takes the draft files and executes them as real commits.
- **Configuration:** `dry_run` and `verbose_level` now reference `workflow_defaults` in the config.
- **Execution Protocol:**
    1.  **Scan & Sort:** Finds and sorts drafts according to `architectural_sorting.priority_order`.
    2.  **Validate:** Checks that the files listed in each draft have pending changes.
    3.  **Execute Loop:** Runs `git add` and `git commit` for each sorted draft.
    4.  **Archive:** Moves the processed `.txt` file to `.gemini/git-commits/processed/`.
- **Error Handling:** Halts immediately on any commit failure.
- **Output:** A final **Execution Results** table.

### `/git:verify-cherrypick`
- **Summary:** Performs authoritative content-level verification of a cherry-pick candidate.
- **Role in Workflow:** Phase 4 of the Automated Cherry-Pick Workflow.
- **Description:** This tool runs `git diff` between a candidate commit and the target branch to see if there is any actual content difference, resolving ambiguity from the `scan` phase.
- **Execution Protocol:** Executes `git diff` in a sequential step.
- **Output:** A report with a clear **Verification Status** (MATCH / MISMATCH) and a **Recommended Action**.

### `/git:stash-dry`
- **Summary:** Strict dry-run analyzer for `git stash` that performs no state mutation.
- **Role in Workflow:** Step 1 of the Safe Stash Workflow.
- **Description:** This command is a critical safety-gate that simulates a `git stash` operation. It inspects the working tree and classifies all changes, providing a detailed report on what *would* happen.
- **Execution Protocol:**
    1.  **Snapshot:** Reads `git status`, diffs, and untracked/ignored files.
    2.  **Simulation:** Determines which files would be included in the stash.
    3.  **Safety Analysis:** It assesses risks, consulting `file_system.ignored_paths` from the config.
    4.  **Scoring & Approval:** Assigns a readiness score and creates a `.git/.stash-dry-approval.json` artifact if safe.
- **Output:** A detailed report previewing the virtual stash, the command to be run, risks, and a final **APPROVED** or **DENIED** decision.

### `/git:stash-exec`
- **Summary:** Executes `git stash` only if a valid dry-run approval artifact exists.
- **Role in Workflow:** Step 2 of the Safe Stash Workflow.
- **Description:** This is the guarded executor for the stash workflow.
- **Execution Protocol:**
    1.  **Approval Verification:** Checks for the `.git/.stash-dry-approval.json` artifact.
    2.  **Validation Rules:** Aborts if approval is invalid or if the current branch is in `git_context.protected_branches`.
    3.  **Execution:** If checks pass, it extracts the command from the artifact and executes it.
    4.  **Cleanup:** Deletes the approval artifact.
- **Output:** A step-by-step report of validation, execution, and cleanup.

---

## 4. The Central Configuration

The logic that maps file paths to Architectural Scopes and resolves conflicts is central to the entire Git Command Suite. This logic is NOT hardcoded within the guide or the tools.

### The Single Source of Truth

All scope definitions, file path patterns, conflict resolution priority rules, branch management policies, and commit conventions are authoritatively defined in the central configuration file:

**`.gemini/commands/git/git-common-config.yaml`**

Please refer to the `scope_registry` and `architectural_sorting` sections within that file for the definitive, up-to-date rules. This approach ensures that the tools and the architecture remain perfectly synchronized without needing to constantly update this documentation.

As a general principle, the system prefers to separate concerns by physical file location to maintain architectural purity in the commit history. For example, even if a change in a `*.js` file is functionally related to a backend feature, it will always belong to the `UI_UX` scope because of its path.

---

## 5. Commit Message Format

The `/git:atomic-commit-gen` command enforces the following strict format to ensure all commits are detailed, context-rich, and machine-parsable.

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

### Components

- **Header:** `[version: vX.Y.Z.XX] type(scope): subject`
    - **`[version: vX.Y.Z.XX]`**: A version tag where `XX` is incremented for each atomic commit within a release cycle.
    - **`type`**: Conventional Commit type (e.g., `feat`, `fix`, `refactor`, `chore`, `docs`, `style`).
    - **`scope`**: The architectural scope (e.g., `core`, `ui`, `config`).
    - **`subject`**: A concise, imperative-mood summary of the change.

- **Body:**
    - **Preamble (Optional):** A brief paragraph explaining the overall goal.
    - **Categories:** The body is broken down into bolded categories for readability. Standard categories include:
        - `Architecture`: Structural changes, new patterns, file movements.
        - `Core Logic`: Business rules, algorithms.
        - `API/Interface`: Endpoint changes, schema updates.
        - `UI Components`: Visual changes, new widgets.
        - `State Management`: Redux/Context updates.
        - `Error Handling`: New exceptions, validation.
        - `Configuration`: Environment variables, constants.
    - **Enriched Details:** Under each change, nested bullet points provide deep context (`Rationale`, `Impact`, `Technical`, `Safety`).
