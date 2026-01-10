# Documentation Strategy: ActionDispatcher & Configuration System

## Objective
Generate comprehensive, production-grade technical documentation for the `ActionDispatcher` runtime system and the `PyNastArbiter` declarative configuration engine within the `AnalyticaX` project.

## Context
The system operates on two distinct layers:
1.  **Runtime Layer:** A WebSocket-driven `Dispatcher -> Handler -> Processor -> Command` execution flow.
2.  **Configuration Layer:** A declarative dependency injection system using `TypedDict` configurations, `manifest.py`, and the `ServiceLocator` pattern in `PyNastArbiter`.

## Directives
-   **Style:** Technical, authoritative, and expansive (Django/FastAPI style).
-   **Format:** Markdown with strict header hierarchy.
-   **Content:** Never summarize; expand on technical details, implementation nuances, and architecture decisions.

## Detailed Documentation Plan

### 1. System Overview
*   **High-Level Architecture:** 
    *   Illustrate the data flow: `Client -> WebSocket -> Consumer -> ActionDispatcher -> ActionHandler -> CommandProcessor -> Command`.
*   **Core Components:** 
    *   `ActionDispatcher`: The central orchestrator.
    *   `RegistryService`: The dynamic component store.
    *   `ServiceLocator`: The global dependency resolver.
    *   `PyNastArbiter`: The configuration authority.
*   **Key Concepts:** 
    *   Contrast **Runtime Execution** (processing logic) vs. **Declarative Configuration** (wiring & setup).

### 2. Runtime Architecture (The "Engine")
*   **The Action Dispatcher:**
    *   Lifecycle management (Initialization, Scope injection, Queue setup).
    *   The `process_actions_loop`: analyzing the infinite async loop, error trapping, and graceful shutdown.
    *   Queue mechanics (`asyncio.Queue`) and consumer interaction.
*   **Action Handlers (`BaseActionHandler`):**
    *   Interface contract (`handle`, `next`, `set_current_action`).
    *   The "Chain of Responsibility" pattern implementation via `self.next()`.
    *   Deep dive into concrete handlers: `PipelineCommandHandler`, `DataFetchHandler`.
*   **Command Processing:**
    *   The role of `CommandProcessor` vs. `Command`.
    *   **The MixResponse Pattern:** Detailed analysis of separating `InternalResponse` (system logic) from `ClientViewResponse` (UI presentation).

### 3. Declarative Configuration (The "Blueprint")
*   **PyNastArbiter Configuration (`PyNastArbiter/config`):**
    *   **`ActionHandlerConfig` (TypedDict):** Explaining every field (`handler_key`, `dependencies`, `response_profiles`).
    *   **Dependency Injection:** How `dependencies` map local aliases (e.g., "load") to global registry keys.
    *   **Security:** The role of `allowed_commands` whitelist.
    *   **Presentation Decoupling:** How `response_profiles` map abstract results to concrete UI definitions.
*   **The Manifest System (`manifest.py`):**
    *   **`ACTION_CORE_MANIFEST`:** Registering singletons, factories, and config objects.
    *   **`ACTION_COMPONENT_MANIFEST`:** Registering concrete classes (Handlers, Processors, Commands).
    *   **Registration Lifecycle:** Tracing `register_action_core_registries` -> `register_action_registry_managers` -> `register_action_components`.

### 4. Implementation Guide (How-To)
*   **Workflow: Creating a New Action:**
    1.  **Define Action:** Create the `Action` data class.
    2.  **Logic:** Implement `Command` and optional `CommandProcessor`.
    3.  **Handler:** Create the `ActionHandler`.
    4.  **Wire-up:** Register in `manifest.py` and `ActionHandlerConfig`.
*   **Configuration Examples:** 
    *   Adding a new Dependency.
    *   Overriding a Response Profile for a specific command.

### 5. Production Readiness & Best Practices
*   **Error Handling Strategy:** 
    *   Using the `PipelineHandlerError` hierarchy (`InvalidActionError`, `ProcessingError`).
    *   Standardized error responses to the client.
*   **Observability:** 
    *   Logging patterns for tracing async action chains.
    *   Debugging "Silent Failures" in the dispatcher loop.
*   **Security:** 
    *   Input validation using `validation_schema_key`.
    *   Command whitelisting.
