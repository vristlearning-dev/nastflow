# NastFlow System: Architecture & Context Summary

This document provides a high-level overview of the `NastFlow` pipeline engine, its core components, architecture, and development context.

## 1. Core Mission

`NastFlow` is a Python-based data processing engine designed to execute a series of data manipulation steps in a predictable and robust manner. It takes a declarative pipeline definition (as a list of steps), compiles it into a validated execution plan, and runs it to produce a final output.

## 2. Core Architecture: The "Compile-and-Run" Model

The engine follows a multi-phase "Compile-and-Run" architecture, separating the user's design-time definition from the validated, runtime execution graph.

### The 4 Phases of Execution:
1.  **Phase 1: Design Time (The Blueprint)**
    *   **Input:** A simple list of `PipelineStep` objects. This is the user-facing definition, typically loaded from a JSON file.
    *   **Key Object:** `schemas.pipeline_step.PipelineStep`

2.  **Phase 2: Compilation & Intermediate Representation (IR)**
    *   **Action:** The `PipelineSpecPlanner` converts the list of `PipelineStep` objects into a `PipelineSpec`. This process resolves dependencies (currently assuming a linear chain) and creates the internal representation (`StepNode`).
    *   **Key Objects:** `core.spec_planner.PipelineSpecPlanner`, `schemas.graph.PipelineSpec`, `schemas.graph.StepNode`

3.  **Phase 3: Validation & Planning**
    *   **Action:**
        1.  `PipelineGraph` ingests the `PipelineSpec`, builds a Directed Acyclic Graph (DAG), and validates its integrity (e.g., checking for cycles, missing dependencies).
        2.  `PipelinePlanner` then takes the validated graph and performs a topological sort to create a deterministic, linear `ExecutionPlan`.
    *   **Key Objects:** `core.graph.PipelineGraph`, `core.planner.PipelinePlanner`, `schemas.runtime.ExecutionPlan`

4.  **Phase 4: Runtime Execution**
    *   **Action:** `PipelineExecutor` iterates through the `ExecutionPlan`, looks up the required operation from the `TransformationRegistryManager`, fetches inputs from the `ArtifactStore`, executes the operation, and stores the output back into the `ArtifactStore`.
    *   **Key Objects:** `core.executor.PipelineExecutor`, `core.store.ArtifactStore`, `core.registry.TransformationRegistryManager`

## 3. Key Components & Modules

-   **`engine.py`**: The high-level public facade (`NastFlowEngine`) that orchestrates all phases.
-   **`core/`**: Contains all the core logic for planning, validation, and execution.
-   **`schemas/`**: Defines all the Data Transfer Objects (DTOs) that represent the state at each phase (`PipelineStep`, `StepNode`, `ExecutionPlan`, `Artifact`).
-   **`operations/`**: Contains the concrete logic for data manipulation.
    -   `io.py`: Implements `DataIOHandler` for reading/writing data (e.g., `read_csv`).
    -   `transform.py`: Implements `DataTransformHandler` for pandas DataFrame operations (e.g., `dropna`, `rename`).
-   **`tests/`**: Contains the end-to-end integration test (`test_engine_e2e.py`) which validates the entire flow from JSON to final artifact.

## 4. State of External Schemas

-   The JSON schemas located at `dataProcessing/Schemas/` (e.g., `DataIOSchema.json`) are currently **out of sync** with the implemented Python code.
-   **The operational source of truth is the Python dictionaries** (`DATA_IO_REGISTRY`, `DATA_TRANSFORM_REGISTRY`) within the `operations/` modules.

## 5. Developer & Agent Tooling

-   **Location:** `.gemini/commands/nastflow/`
-   **Commands:**
    -   `generate-pipeline-steps.toml`: A prompt template to guide the agent in generating valid `PipelineStep` JSON.
    -   `verify-pipeline-ops.toml`: A prompt template to guide the agent in auditing a pipeline definition against the codebase registries.
    -   `test-pipeline.toml`: A command to execute the end-to-end integration test.
-   **Scripts:** `.scripts/sync_pipeline.sh` is a Bash utility for syncing test fixtures.
