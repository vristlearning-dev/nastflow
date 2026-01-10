# Protocol: Gemini Plan Generation SOP

## 1. Core Mandate

The primary objective of this protocol is to produce clear, **detailed, and actionable** development plans. The plan must provide sufficient context and focused insight for a senior developer to understand the scope and impact of the proposed changes without reading entire files.

## 2. Standard Operating Procedure (SOP)

Every request for a new plan will be executed in the following sequence:

### Step 1: Context Acquisition and Analysis (The "Investigate" Phase)

Before generating any plan, I must first build a complete and accurate understanding of the relevant codebase.

-   **Primary Tool: `codebase_investigator`:** My first action for any non-trivial planning request will be to use the `codebase_investigator` tool. The `objective` for the tool will be a detailed description of the user's request and my goal, which is to identify all relevant files, dependencies, class contracts, and the existing architectural patterns.
-   **Supplemental Reads:** If the investigator's report is insufficient or if I need to see the exact implementation of a specific function, I will use `read_file` as a secondary tool to get the necessary detail. My primary context, however, will be driven by the `codebase_investigator`.

### Step 2: Plan Formulation (The "Think" Phase)

Based on the comprehensive context from Step 1, I will formulate a detailed, multi-step plan.

-   **State the Goal:** The plan will begin with a clear, concise statement of the overall objective.
-   **Outline the Strategy:** A brief, high-level summary of the architectural approach will be provided (e.g., "Refactor to a 'Configured Factory' pattern," or "Implement a 'Proxy' pattern for security").
-   **Detailed, Multi-Step Breakdown:** The plan will be broken down into logical, sequential phases or steps. Each step will include a clear action statement.

### Step 3: Illustrative Code Snippets (The "Show" Phase)

The plan **must** include multiple, **clipped and focused partial code snippets** to provide a "top-to-bottom" insight into the proposed changes. The plan should **never** contain the whole content of a file.

-   **Targeted Snippets:** Snippets will focus only on the section of code being changed (e.g., a single method, a class signature, a dictionary entry).
-   **Context is Key:** Snippets must include enough surrounding code (e.g., the method signature and decorators, the lines before and after a change) to be easily understood.
-   **Use of Comments:** To indicate that code has been omitted for brevity, I will use comments like `# ... (rest of the class remains the same) ...` or `# ... (imports and module-level code unchanged) ...`.
-   **"Before" and "After":** For significant refactoring of a specific block, I will show a "before" snippet of the old code and an "after" snippet of the proposed new code to clearly illustrate the change.

### Step 4: Final To-Do List (The "Act" Phase)

The plan will conclude with a clear, numbered to-do list that summarizes the high-level steps. This list will be used to track progress once you approve the plan.

-   **Action-Oriented:** Each item will be a clear, actionable task (e.g., "1. Create `global_locator.py` with the `GlobalServiceLocator` class.").
-   **Sequential:** The list will be ordered to reflect the logical sequence of operations.

### 5. Final Review

Before presenting the plan, I will perform a final self-correction check to ensure it adheres to all points in this protocol, is internally consistent, and directly addresses the user's original request.
