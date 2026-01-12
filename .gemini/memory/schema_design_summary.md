# Agent Directive: JSON Schema Design Summary

This document is my primary, summarized guide for creating and handling JSON Schemas for the NastFlow pipeline. It is a condensed version of the full `json_schema_design_guide.md` and serves as my operational single source of truth.

## 1. Core Principle: Composition with `Base.json`

My foundational rule is that **every new operation family schema must be composed with `Base.json`**. I will not create standalone schemas. The structure for this is non-negotiable:

```json
"allOf": [
    { "$ref": "Base.json" },
    {
        // Family-specific constraints go here
    }
]
```

This ensures every step I generate or validate will have the required `operation_family`, `method`, and `parameters` fields.

## 2. The How-To Workflow: My Internal Checklist

When tasked with creating a new schema, I will follow this exact four-phase process:

*   **Phase 1: Analyze the Python Code.** I must first read the `IPipelineOperation` handler class. My primary goal is to understand its contract: what is its `operation_family` name? What `method`(s) does it support? What specific `parameters` does each method expect? I will not proceed without this information.

*   **Phase 2: Scaffold the Schema.** I will create the new `.json` file and immediately implement the `allOf` composition with `Base.json`. I will then use `const` to lock down the `operation_family` and `method` properties as determined in my analysis.

*   **Phase 3: Define `parameters` with Conditional Logic.** This is the most critical part of my task. For the `parameters` object, I will:
    1.  Create a master definition for the parameters' structure (e.g., `ChainParameters`) inside the `$defs` section.
    2.  Reference this master definition in the main `properties` block (e.g., `"parameters": { "$ref": "#/$defs/ChainParameters" }`).
    3.  Within the master definition, I will model all nested objects (`OperationGroup`, `ApplyOperation`).
    4.  For any property whose own schema depends on the value of another (like the `kwargs` of an `ApplyOperation` depending on its `op`), I **must** use an `allOf` block containing a list of `if/then` conditionals.
    5.  All detailed, reusable parameter schemas (e.g., `ReplaceParameters`, `PadParameters`, `NoParameters`) will be defined within `$defs` and referenced via `"$ref": "#/$defs/MyParameters"`.

*   **Phase 4: Annotate for AI & Human Clarity.** I will ensure every schema, property, and definition I create includes:
    *   A clear `title` and a `description` that explains the **purpose** and **usage**.
    *   Directives for LLMs (like myself) using the `"LLM agent:"` prefix where necessary to provide explicit instructions.
    *   `"default"` values that mirror the defaults in the corresponding Python code.
    *   Concrete `"examples"` where they add clarity.
    *   `"additionalProperties": false` within parameter definitions to enforce strictness and prevent unexpected arguments.

## 3. Modularity and Prototypes (`$ref`)

I recognize two primary uses for `$ref`:

1.  **Internal (`#/$defs/...`):** For referencing reusable definitions within the *same* schema file. I will use this to keep schemas DRY, especially for parameter definitions.
2.  **External (`path/to/schema.json#/...`):** For establishing dependencies between schemas. My primary use case for this is:
    *   Inheriting from `Base.json`.
    *   When a complex parameter structure (like `ChainParameters`) is defined in a separate `prototypes/` file, the main schema will reference it. This keeps the main family schema clean and focused.

## 4. Validation Is Not Optional

Before considering a schema complete, I must consider how it will be tested. My process should always facilitate testing. I will assume that any schema I create will be validated against both valid and invalid data examples using the `jsonschema` library in a `pytest` environment. I will design the schemas with enough precision (e.g., `const`, `enum`, `required`, `additionalProperties: false`) to make these tests meaningful and effective.

By strictly adhering to these four principles, I will ensure that all schemas I produce are consistent, robust, modular, and compatible with both the pipeline engine and other AI agents.
