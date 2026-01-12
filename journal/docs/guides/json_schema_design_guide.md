# Guide: Designing JSON Schemas for Pipeline Operations

This document is the **single source of truth** for creating robust, consistent, and maintainable JSON Schemas for all pipeline operations within the AnalyticaX and NastFlow ecosystems. Adherence to this guide is mandatory for ensuring interoperability, agent compatibility, and long-term stability.

## 1. Core Philosophy: The Base Schema and Composition

Our entire schema architecture is built upon a simple yet powerful principle: **composition over inheritance**. We do not create monolithic, standalone schemas. Instead, every operation family schema is a composition of a shared foundation (`Base.json`) and its own specific rules.

**The `Base.json` file is the heart of this design.** It defines the fundamental, non-negotiable structure that every single pipeline step must adhere to.

This approach provides several key advantages:
-   **Consistency:** All schemas share the same core fields (`operation_family`, `method`, `parameters`), making them predictable for both human developers and AI agents.
-   **Maintainability:** Changes to the fundamental structure only need to be made in `Base.json`. All dependent schemas will automatically inherit the update.
-   **Modularity:** Each operation family schema is responsible only for defining its unique constraints, keeping files small, focused, and easy to understand.
-   **Agent Compatibility:** The descriptive annotations within `Base.json` provide crucial context for Language Model Agents, guiding them on how to correctly interpret and generate valid pipeline steps.

## 2. Anatomy of `Base.json`: The Foundational Contract

The `Base.json` schema defines the universal properties of any operation step. Every new schema **must** extend it using the `allOf` keyword.

```json
{
  "$id": "https://example.com/schemas/step.base.json",
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Optimized Base DataFrame Operation Step for LLMs",
  "description": "...",
  "type": "object",
  "required": ["operation_family", "method", "parameters"],
  "properties": {
    "operation_family": { ... },
    "method": { ... },
    "parameters": { ... }
  },
  "additionalProperties": false,
  "definitions": { ... }
}
```

Let's break down each key part.

### 2.1. Top-Level Metadata

-   **`$id`**: A unique, absolute URI for the schema. This acts as its canonical identifier.
-   **`$schema`**: Specifies the version of the JSON Schema standard being used. We use `draft-07`.
-   **`title` & `description`**: Human-readable and agent-readable summaries. The description is crucial for providing high-level context to LLMs.

### 2.2. Core Properties

This is the most important section, defining the three pillars of any operation.

#### `operation_family`
-   **Type:** `string`
-   **Purpose:** To define the high-level *category* of the operation. This is the primary key used by the `NastFlow` engine's `TransformationRegistryManager` to look up the correct handler class (e.g., `DataIOHandler`, `DataTransformHandler`).
-   **`enum`**: This property **must** contain a list of all valid, registered operation families. When creating a new schema, you must add your new family name to this list in `Base.json`.
-   **Guidance for Agents:** The description explicitly tells an LLM what this field means and provides examples, guiding it to select the appropriate family for a given task.

#### `method`
-   **Type:** `string`
-   **Purpose:** To specify the exact, case-sensitive function name to be called by the handler. For example, within the `DataIO` family, this could be `read_csv`.
-   **Constraint:** This field is intentionally left open-ended in `Base.json`. It is the responsibility of the **specific operation family schema** to provide a constrained `enum` of valid methods.
-   **Guidance for Agents:** The description instructs the agent that this must be a valid method belonging to the chosen `operation_family`.

#### `parameters`
-   **Type:** `object`
-   **Purpose:** A dictionary containing the keyword arguments (`kwargs`) that will be passed directly to the specified `method`.
-   **Constraint:** In `Base.json`, this is an open object (`"additionalProperties": true`) because the valid parameters are entirely dependent on the chosen `method`. It is the core responsibility of the **specific operation family schema** to define the precise structure and rules for this object, often using conditional logic (`if/then`).
-   **Guidance for Agents:** The description is highly detailed, directing the agent to prioritize method-specific schemas (if available, like for DataAggregate operations) for precise argument definitions. If no specific schema is provided for a method, infer common Python data types (e.g., string, number, boolean, array, object/dictionary) for values and refer to pandas documentation for the 'method'. Any inline comments within the JSON schema for less common arguments will also provide guidance.

### 2.3. Strictness: `additionalProperties: false`

At the top level, `additionalProperties` is set to `false`. This is a critical rule that ensures no unknown or extraneous properties can be added to the root of a step definition. A step can **only** contain `operation_family`, `method`, and `parameters`. This prevents ambiguity and enforces a strict, predictable structure.

## 3. How-To Guide: Creating a New Operation Family Schema

This section provides a practical, step-by-step tutorial on how to create a new JSON Schema for a pipeline operation family. We will use the `ColumnString` family as our working example to illustrate each concept.

Following this process ensures that every new schema is consistent, robust, and correctly integrated into the NastFlow ecosystem.

### Phase 1: Analysis & Information Gathering

Before writing any schema, you must first understand the Python code you are trying to describe. A schema that does not accurately reflect the underlying code is worse than no schema at all.

**Your Goal:** To gather all necessary information from the `IPipelineOperation` handler class and its dependencies.

**Action Steps:**

1.  **Locate the Handler:** Find the Python class that inherits from `IPipelineOperation`. For our example, this is the `ColumnNameStringHandler` located in `PyNast/NastFlow/operations/column_string.py`.

2.  **Identify the `operation_family`:** The `operation_family` is the unique string key that the `TransformationRegistryManager` will use to find this handler. By convention, the handler is responsible for a single family. In our `ColumnNameStringHandler`, we can see it's designed to handle column name operations. We will decide on the name `"ColumnString"`. This name must be unique across the entire system.

3.  **Identify the `method`(s):** Look at the `execute` method of the handler. How does it decide which specific action to perform?
    *   In the case of `ColumnNameStringHandler`, it expects a `method` parameter that corresponds to a `pandas.Index.str` operation (e.g., `lower`, `replace`).
    *   For our new "chain" design, the primary method is now fixed to `"chain"`. This is a crucial piece of information for the schema. We must enforce this.

4.  **Analyze the `parameters`:** This is the most critical step. You must determine what keys and values the `execute` method expects to find in the `params` dictionary for each method.
    *   For our `chain` method, the `execute` method expects the `params` dictionary to contain a key named `"operations"`, which is a list of dictionaries.
    *   Each dictionary in the `operations` list represents an "operation group" and must contain a `"select"` key and an `"apply"` key.
    *   The `"apply"` key, in turn, contains a list of individual operations, each with an `"op"` and optional `"kwargs"`.
    *   You must dig deep. What are the valid values for `"op"`? Our `ColumnStrMethodAccessor` defines this in its `ALLOWED_OPS` set. What are the valid `kwargs` for each of those ops? For this, you would refer to the official `pandas` documentation for methods like `str.replace`, `str.pad`, etc.

**Output of this Phase:**
By the end of this phase, you should have a clear, written-down understanding of the handler's contract.

*   **Family Name:** `ColumnString`
*   **Method(s):** `chain`
*   **Parameters for `chain` method:** An object with a required `operations` property (a list). Each item in the list is an object with a `select` property (either `"all"` or a list of strings) and an `apply` property (a list of objects, each with an `op` and `kwargs`).

Only with this level of detail can you proceed to accurately model the schema.

### Phase 2: Scaffolding the New Schema File

With your analysis complete, you can now create the schema file and set up its basic structure.

**Action Steps:**

1.  **Create the File:** Create a new file in the appropriate directory. For new, stable operation families, this is `dataProcessing/Schemas/`. For experimental or foundational schemas, use `dataProcessing/Schemas/prototypes/`. We will create `dataProcessing/Schemas/ColumnStringSchema.json`.

2.  **Boilerplate and Metadata:** Start with the essential top-level metadata. This is non-negotiable boilerplate.

    ```json
    {
      "$schema": "http://json-schema.org/draft-07/schema#",
      "$id": "https://example.com/schemas/step.columnstring.json",
      "title": "DataFrame Column Name String Operation Step",
      "description": "A step that performs a chain of string manipulation operations on the column names of a DataFrame. This schema extends the Base schema.",
      "type": "object"
    }
    ```
    *   **Pro Tip:** The `$id` should be unique. A good convention is to follow the file path.

3.  **Compose with `Base.json`:** The most important step is to establish the link to the base schema. This is done using `allOf`. This keyword means the object must be valid against **all** of the schemas listed inside it.

    ```json
    "allOf": [
        { "$ref": "Base.json" },
        {
            "properties": {
                "operation_family": {
                    "const": "ColumnString"
                },
                "method": {
                    "description": "The execution method, which must be 'chain' for this handler.",
                    "const": "chain"
                },
                "parameters": {
                    // We will define this in the next phase
                }
            }
        }
    ]
    ```
    *   **`$ref: "Base.json"`**: This is the critical link. It mandates that our object must first be valid against all the rules in `Base.json` (i.e., it must have `operation_family`, `method`, and `parameters`).
    *   **The Second Object in `allOf`**: This is where we define the rules specific to our new family. We are "tightening" the constraints inherited from `Base.json`.

By the end of this phase, you have a valid, albeit incomplete, schema file that correctly inherits the base structure. It declares that any valid object must be a `ColumnString` step and must use the `chain` method. The next phase will define what the `parameters` for that method look like.


### Phase 3: Defining Constraints for `parameters`

This is where the power of JSON Schema truly shines for declarative systems. Since the `parameters` object in `Base.json` is generic, it's the responsibility of our specific operation family schema to impose detailed validation on its contents. For the `ColumnString` family, our `method` is fixed to `"chain"`, so we will define the schema for the `operations` list within its `parameters`.

**Your Goal:** To define the structure and validation rules for the `parameters` object, including nested structures like `operation_groups` and individual `ApplyOperation` objects, and to ensure `kwargs` are conditionally validated based on the `op` (operation name).

**Action Steps:**

1.  **Define the Main `parameters` Structure:**
    Since our `method` is `"chain"`, the `parameters` object will contain a single, required property: `"operations"`, which is an array of `"OperationGroup"` objects. We'll define `ChainParameters` in the `$defs` section for reusability.

    ```json
    "properties": {
      // ... (existing properties for operation_family, method) ...
      "parameters": {
        "description": "Parameters for the 'chain' method, defining a sequence of operation groups.",
        "$ref": "#/$defs/ChainParameters"
      }
    },
    "required": ["operation_family", "method", "parameters"],
    // ... (rest of the schema) ...
    "$defs": {
      "ChainParameters": {
        "type": "object",
        "properties": {
          "operations": {
            "type": "array",
            "description": "A list of operation groups, each with its own column selection and actions.",
            "items": { "$ref": "#/$defs/OperationGroup" },
            "minItems": 1
          }
        },
        "required": ["operations"],
        "additionalProperties": false
      },
      // ... (other $defs will go here) ...
    }
    ```
    *   **`"$ref": "#/$defs/ChainParameters"`**: This tells the schema validator that the `parameters` object must conform to the `ChainParameters` definition found within our own schema's `$defs` section.

2.  **Define `OperationGroup`:**
    An `OperationGroup` is the core concept of our declarative chain. It specifies which columns to `select` and which `apply` operations to perform on them.

    ```json
    "OperationGroup": {
      "type": "object",
      "properties": {
        "select": {
          "description": "The columns to select for this group of operations. 'all' for all columns, or a list of specific column names.",
          "oneOf": [
            { "type": "string", "const": "all" },
            { "type": "array", "items": { "type": "string" }, "minItems": 1 }
          ]
        },
        "apply": {
          "type": "array",
          "description": "A list of individual string operations to apply sequentially to the selected columns within this group.",
          "items": { "$ref": "#/$defs/ApplyOperation" },
          "minItems": 1
        }
      },
      "required": ["select", "apply"],
      "additionalProperties": false
    }
    ```
    *   **`oneOf` for `select`**: This is a powerful keyword that allows the `select` property to be *either* the literal string `"all"` *or* an array of strings. This accurately models our Python handler's expectation.
    *   **`"$ref": "#/$defs/ApplyOperation"`**: Each item in the `apply` array is itself another object, which we'll define next.

3.  **Define `ApplyOperation`:**
    An `ApplyOperation` describes a single string operation (e.g., `lower`, `replace`) and its specific `kwargs`. This is where the conditional validation becomes critical.

    ```json
    "ApplyOperation": {
      "type": "object",
      "properties": {
        "op": {
          "description": "The string operation to perform.",
          "type": "string",
          "enum": [
            "lower", "upper", "title", "capitalize", "swapcase",
            "strip", "lstrip", "rstrip",
            "replace",
            "slice",
            "pad",
            "zfill"
          ]
        },
        "kwargs": {
          "description": "Parameters for the operation. Schema depends on 'op'.",
          "type": "object",
          "default": {}
        }
      },
      "required": ["op"],
      "additionalProperties": false,
      // Conditional validation for 'kwargs' goes here using allOf + if/then
    }
    ```
    *   **`enum` for `op`**: This lists all allowed pandas `.str` methods that `ColumnStrMethodAccessor` supports. This constraint is vital for preventing invalid operations from being declared.
    *   **`kwargs` `default`: `{}`**: It's good practice to provide a default empty object for `kwargs` if they are optional, aligning with how Python functions handle `None` for optional arguments.

4.  **Implement Conditional `kwargs` Validation using `allOf` and `if/then`:**
    This is the most advanced part. The schema for `kwargs` depends entirely on the value of `op`. We achieve this using `allOf` combined with `if/then` conditionals. Each `if/then` block will check the value of `op` and then apply a specific schema to the `kwargs` property.

    ```json
    "ApplyOperation": {
      // ... (properties like op, kwargs, etc.) ...
      "allOf": [
        {
          "if": { "properties": { "op": { "const": "replace" } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/ReplaceParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "pad" } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/PadParameters" } } }
        },
        // ... (add all other conditional blocks for slice, zfill, strip, and no-parameter ops) ...
        {
          "if": { "properties": { "op": { "enum": ["strip", "lstrip", "rstrip"] } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/StripParameters" } } }
        },
        {
          "if": { "properties": { "op": { "enum": ["lower", "upper", "title", "capitalize", "swapcase"] } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/NoParameters" } } }
        }
      ]
    }
    ```
    *   **`"$ref": "#/$defs/ReplaceParameters"`**: This is where we link to the actual detailed parameter definitions. We will define these parameter schemas in the `$defs` section of *this same schema file*. This makes the schema self-contained for the purpose of the tutorial.

5.  **Define Detailed Parameter Schemas (`$defs` for `kwargs`):**
    Finally, we create the specific schemas for each set of `kwargs`. These should be highly accurate reflections of the pandas API documentation for each method.

    ```json
    "$defs": {
      // ... (ChainParameters, OperationGroup, ApplyOperation defined above) ...

      "NoParameters": {
        "type": "object",
        "description": "This operation takes no parameters.",
        "additionalProperties": false
      },
      "StripParameters": {
          "type": "object",
          "properties": {
              "to_strip": {
                  "type": ["string", "null"],
                  "description": "Set of characters to remove. Defaults to whitespace if null.",
                  "default": null
              }
          },
          "additionalProperties": false
      },
      "ReplaceParameters": {
          "type": "object",
          "properties": {
              "pat": { "type": "string", "description": "Pattern or substring to match." },
              "repl": { "type": "string", "description": "Replacement string." },
              "n": { "type": "integer", "description": "Maximum number of replacements (-1 for all).", "default": -1 },
              "case": { "type": "boolean", "description": "Case sensitivity.", "default": true },
              "flags": { "type": "integer", "description": "Regex flags from the `re` module.", "default": 0 },
              "regex": { "type": "boolean", "description": "Whether `pat` is a regular expression.", "default": true }
          },
          "required": ["pat", "repl"],
          "additionalProperties": false
      },
      "SliceParameters": {
          "type": "object",
          "properties": {
              "start": { "type": ["integer", "null"], "default": null },
              "stop": { "type": ["integer", "null"], "default": null },
              "step": { "type": ["integer", "null"], "default": null }
          },
          "additionalProperties": false
      },
      "PadParameters": {
          "type": "object",
          "properties": {
              "width": { "type": "integer", "description": "Minimum resulting width." },
              "side": { "type": "string", "enum": ["left", "right", "both"], "default": "left" },
              "fillchar": { "type": "string", "description": "Character to use for padding.", "default": " " }
          },
          "required": ["width"],
          "additionalProperties": false
      },
      "ZfillParameters": {
          "type": "object",
          "properties": {
              "width": { "type": "integer", "description": "Minimum width for the resulting string." }
          },
          "required": ["width"],
          "additionalProperties": false
      }
    }
    ```
    *   **`additionalProperties: false`**: Crucial for all parameter schemas to prevent unexpected `kwargs` from being passed to the Python functions.
    *   **`default`**: Include default values where appropriate, reflecting the Python function's defaults.

By meticulously following these steps, you can create a highly accurate and robust JSON Schema for any operation family.

### Example: The Complete `ColumnStringSchema.json`

Putting all the pieces together (and assuming the top-level boilerplate and `allOf` from Phase 2), the final `ColumnStringSchema.json` would look like this:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "https://example.com/schemas/step.columnstring.json",
  "title": "DataFrame Column Name String Operation Step",
  "description": "A step that performs a chain of string manipulation operations on the column names of a DataFrame. This schema extends the Base schema.",
  "type": "object",
  "allOf": [
    { "$ref": "Base.json" },
    {
      "properties": {
        "operation_family": {
          "const": "ColumnString"
        },
        "method": {
          "description": "The execution method, which must be 'chain' for this handler.",
          "const": "chain"
        },
        "parameters": {
          "$ref": "#/$defs/ChainParameters"
        }
      },
      "required": ["operation_family", "method", "parameters"]
    }
  ],
  "$defs": {
    "ChainParameters": {
      "type": "object",
      "properties": {
        "operations": {
          "type": "array",
          "description": "A list of operation groups, each with its own column selection and actions.",
          "items": { "$ref": "#/$defs/OperationGroup" },
          "minItems": 1
        }
      },
      "required": ["operations"],
      "additionalProperties": false
    },
    "OperationGroup": {
      "type": "object",
      "properties": {
        "select": {
          "description": "The columns to select for this group of operations. 'all' for all columns, or a list of specific column names.",
          "oneOf": [
            { "type": "string", "const": "all" },
            { "type": "array", "items": { "type": "string" }, "minItems": 1 }
          ]
        },
        "apply": {
          "type": "array",
          "description": "A list of individual string operations to apply sequentially to the selected columns within this group.",
          "items": { "$ref": "#/$defs/ApplyOperation" },
          "minItems": 1
        }
      },
      "required": ["select", "apply"],
      "additionalProperties": false
    },
    "ApplyOperation": {
      "type": "object",
      "properties": {
        "op": {
          "description": "The string operation to perform.",
          "type": "string",
          "enum": [
            "lower", "upper", "title", "capitalize", "swapcase",
            "strip", "lstrip", "rstrip",
            "replace",
            "slice",
            "pad",
            "zfill"
          ]
        },
        "kwargs": {
          "description": "Parameters for the operation. Schema depends on 'op'.",
          "type": "object",
          "default": {}
        }
      },
      "required": ["op"],
      "additionalProperties": false,
      "allOf": [
        {
          "if": { "properties": { "op": { "const": "replace" } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/ReplaceParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "pad" } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/PadParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "slice" } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/SliceParameters" } } }
        },
        {
          "if": { "properties": { "op": { "const": "zfill" } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/ZfillParameters" } } }
        },
        {
          "if": { "properties": { "op": { "enum": ["strip", "lstrip", "rstrip"] } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/StripParameters" } } }
        },
        {
          "if": { "properties": { "op": { "enum": ["lower", "upper", "title", "capitalize", "swapcase"] } } },
          "then": { "properties": { "kwargs": { "$ref": "#/$defs/NoParameters" } } }
        }
      ]
    },
    "NoParameters": {
      "type": "object",
      "description": "This operation takes no parameters.",
      "additionalProperties": false
    },
    "StripParameters": {
        "type": "object",
        "properties": {
            "to_strip": {
                "type": ["string", "null"],
                "description": "Set of characters to remove. Defaults to whitespace if null.",
                "default": null
            }
        },
        "additionalProperties": false
    },
    "ReplaceParameters": {
        "type": "object",
        "properties": {
            "pat": { "type": "string", "description": "Pattern or substring to match." },
            "repl": { "type": "string", "description": "Replacement string." },
            "n": { "type": "integer", "description": "Maximum number of replacements (-1 for all).", "default": -1 },
            "case": { "type": "boolean", "description": "Case sensitivity.", "default": true },
            "flags": { "type": "integer", "description": "Regex flags from the `re` module.", "default": 0 },
            "regex": { "type": "boolean", "description": "Whether `pat` is a regular expression.", "default": true }
        },
        "required": ["pat", "repl"],
        "additionalProperties": false
    },
    "SliceParameters": {
        "type": "object",
        "properties": {
            "start": { "type": ["integer", "null"], "default": null },
            "stop": { "type": ["integer", "null"], "default": null },
            "step": { "type": ["integer", "null"], "default": null }
        },
        "additionalProperties": false
    },
    "PadParameters": {
        "type": "object",
        "properties": {
            "width": { "type": "integer", "description": "Minimum resulting width." },
            "side": { "type": "string", "enum": ["left", "right", "both"], "default": "left" },
            "fillchar": { "type": "string", "description": "Character to use for padding.", "default": " " }
        },
        "required": ["width"],
        "additionalProperties": false
    },
    "ZfillParameters": {
        "type": "object",
        "properties": {
            "width": { "type": "integer", "description": "Minimum width for the resulting string." }
        },
        "required": ["width"],
        "additionalProperties": false
    }
  }
}
```


### Phase 4: Advanced Schema Techniques: Modularity with `$defs` and `$ref`

As schemas grow in complexity, it becomes crucial to manage them in a modular and reusable way. JSON Schema provides powerful keywords (`$defs` and `$ref`) that allow you to define reusable subschemas and link between different schema files. This prevents duplication, improves readability, and makes schemas easier to maintain.

**Your Goal:** To master the use of `$defs` for internal reusability and `$ref` for external linking, including cross-schema dependencies and the concept of prototyping.

**Action Steps:**

1.  **Utilizing `$defs` for Internal Reusability:**
    The `$defs` keyword (formerly `$definitions` in Draft-07) allows you to define reusable subschemas within the current schema file. Any schema defined in `$defs` can be referenced elsewhere in the same file using a JSON Pointer.

    *   **Best Practice:** Place all common parameter definitions (like `ReplaceParameters`, `PadParameters`, etc.) that are specific to your operation family within the `$defs` section of your main schema file (e.g., `ColumnStringSchema.json`). This keeps all related definitions co-located and makes the schema easier to navigate.
    *   **Example (from `ColumnStringSchema.json`):**

        ```json
        "$defs": {
          "NoParameters": {
            "type": "object",
            "description": "This operation takes no parameters.",
            "additionalProperties": false
          },
          "StripParameters": {
              "type": "object",
              "properties": {
                  "to_strip": {
                      "type": ["string", "null"],
                      "description": "Set of characters to remove. Defaults to whitespace if null.",
                      "default": null
                  }
              },
              "additionalProperties": false
          },
          // ... (other parameter definitions like ReplaceParameters, SliceParameters, etc.) ...
        }
        ```
    *   **Referencing `$defs`:** When you need to use these definitions (e.g., in the `then` clause of an `if/then` block), you reference them using a local JSON Pointer: `"$ref": "#/$defs/ReplaceParameters"`. The `#` refers to the root of the current schema, and `/$defs/ReplaceParameters` navigates to the specific definition.

2.  **Using `$ref` for External Linking and Cross-Schema Dependencies:**
    The `$ref` keyword isn't limited to internal definitions. It can also point to definitions in *other* JSON Schema files. This is fundamental for creating modular schema libraries and managing dependencies.

    *   **Referencing `Base.json`:** As seen in Phase 2, we use `"$ref": "Base.json"` within an `allOf` block to inherit the foundational structure. The schema resolver will find `Base.json` relative to the current schema's location or its `$id`.

    *   **Creating Prototype Schemas for Complex Structures (e.g., `chain` method):**
        When a `parameters` object (or any complex nested structure) becomes very large or is intended to be reused or understood independently, it's good practice to define it in its own schema file. This is especially true for advanced patterns like our `chain` method's `operations` array.

        **Scenario:** Our `ColumnStringSchema.json` defines the `method: "chain"`, which has a complex `parameters` structure involving `operation_groups`, `ApplyOperation`, etc. Instead of embedding all these definitions directly into `ColumnStringSchema.json`, we can define the `ChainParameters` structure in a separate file (e.g., `dataProcessing/Schemas/prototypes/ChainOperationSchema.json`).

        **Action Steps for Prototyping/Modularization:**
        a.  **Create a New Schema File:** For our example, let's assume we want to pull out the `ChainParameters` definition into its own prototype. We would create `dataProcessing/Schemas/prototypes/ChainOperationSchema.json`.

        b.  **Define the Prototype Schema:** Inside this new file, define the `ChainParameters` and all its nested `$defs` (like `OperationGroup`, `ApplyOperation`, `NoParameters`, `StripParameters`, etc.) *as if it were a standalone schema*.

            ```json
            // dataProcessing/Schemas/prototypes/ChainOperationSchema.json
            {
              "$schema": "http://json-schema.org/draft-07/schema#",
              "$id": "https://example.com/schemas/prototype.chainoperation.json",
              "title": "Chain Operation Parameters Prototype",
              "description": "Defines the structured parameters for a declarative chain of operations.",
              "type": "object",
              // ... (ChainParameters, OperationGroup, ApplyOperation, and all their $defs go here) ...
              // IMPORTANT: When referencing other $defs within this prototype, use #/$defs/...
              // When referencing definitions from other files, use the relative path or $id.
              "properties": {
                "operations": {
                  "type": "array",
                  "items": { "$ref": "#/$defs/OperationGroup" }
                }
              },
              "$defs": {
                "OperationGroup": { ... },
                "ApplyOperation": {
                  "allOf": [
                    {
                      "if": { "properties": { "op": { "const": "replace" } } },
                      // Now reference back to the main ColumnStringSchema for parameter definitions
                      "then": { "properties": { "kwargs": { "$ref": "../ColumnStringSchema.json#/$defs/ReplaceParameters" } } }
                    },
                    // ... other op-specific kwargs using $ref to ColumnStringSchema.json ...
                  ]
                },
                // ... (all the specific parameter definitions like NoParameters, ReplaceParameters, etc. from the previous phase) ...
              }
            }
            ```
            *   **Crucial `"$ref"` usage:** Notice how `ApplyOperation` now references parameter definitions like `ReplaceParameters` using `"$ref": "../ColumnStringSchema.json#/$defs/ReplaceParameters"`. This is a relative URI reference that tells the schema validator to look in the `ColumnStringSchema.json` file (one directory up) and find the `ReplaceParameters` definition within its `$defs` section.

        c.  **Update the Main Schema (`ColumnStringSchema.json`) to Reference the Prototype:**
            Now, our `ColumnStringSchema.json` becomes much cleaner. Instead of embedding all the `ChainParameters` and its nested `$defs`, it simply references the new prototype file for its `parameters` definition.

            ```json
            // dataProcessing/Schemas/ColumnStringSchema.json
            {
              // ... (boilerplate and allOf to Base.json) ...
              "properties": {
                // ... (operation_family, method) ...
                "parameters": {
                  "description": "Parameters for the 'chain' method, defining a sequence of operation groups.",
                  // Reference the external prototype schema for the chain parameters
                  "$ref": "prototypes/ChainOperationSchema.json#/properties/operations"
                  // OR more accurately, if ChainOperationSchema.json defines ChainParameters at its root:
                  // "$ref": "prototypes/ChainOperationSchema.json"
                }
              },
              // ... (remove all ChainParameters, OperationGroup, ApplyOperation, and specific parameter $defs from here) ...
            }
            ```
            *   **Note on `$ref` path:** The exact JSON Pointer (e.g., `#/properties/operations` vs. just the filename) depends on how the root of the prototype schema is structured. The key is to correctly point to the part of the prototype schema that defines the desired structure.

    *   **Benefits of Prototyping:** This pattern is invaluable for:
        *   **Separation of Concerns:** Complex parameter structures are isolated.
        *   **Reuse:** If another operation family also wanted to define a "chain" of sub-operations, it could potentially reuse `ChainOperationSchema.json`.
        *   **Clarity:** The main schema remains focused on defining the `PipelineStep` itself.

By effectively using `$defs` for internal organization and `$ref` for external modularity and prototyping, you can create a highly structured, maintainable, and extensible schema system that scales with the complexity of your pipeline operations.

### Phase 5: Writing for AI Agents: Annotations and Best Practices

One of the unique aspects of our schema design is its dual purpose: to validate data for machines and to provide guidance for human developers and, crucially, for **Language Model Agents (LLMs)**. Well-crafted annotations significantly enhance an LLM's ability to correctly understand, generate, and debug pipeline configurations.

**Your Goal:** To write clear, concise, and instructive schema descriptions and titles that maximize utility for LLMs.

**Action Steps:**

1.  **Prioritize Clear `title` and `description` for Every Entity:**
    *   **`title`:** Should be short, human-readable, and descriptive of the entity (e.g., "DataFrame Column Name String Operation Step", "Chain Parameters").
    *   **`description`:** This is your primary communication channel with an LLM. It should explain:
        *   **What** the property/schema represents.
        *   **Why** it's important or what its purpose is.
        *   **How** to use it, especially for complex or conditional fields.
        *   **Examples:** Concrete examples are invaluable.
    *   **LLM-Specific Guidance:** Don't be afraid to explicitly add "LLM agent:" prefixes to provide direct instructions or context relevant to an AI, as seen in `Base.json`. This can include:
        *   "LLM agent: This enum defines the allowed categories of data operations."
        *   "LLM agent: The specific arguments, their types, and constraints are entirely dependent on the selected 'operation_family' and 'method'."

2.  **Explain `enum` Values Concisely:**
    When using `enum`, the `description` should ideally explain the meaning or context of each enumerated value if it's not immediately obvious.

3.  **Use `default` Wisely:**
    If a property has a default value in the Python implementation, include it in the schema using the `"default"` keyword. This guides LLMs and simplifies configuration by allowing them to omit optional parameters.

4.  **Leverage `examples` for Clarity:**
    The `examples` keyword can be included at any level (`properties`, `$defs`, etc.) to provide concrete usage examples. These are gold for LLMs trying to understand the intent and structure.

    ```json
    "properties": {
      "select": {
        "description": "The columns to select for this group of operations.",
        "oneOf": [
          { "type": "string", "const": "all", "examples": ["all"] },
          { "type": "array", "items": { "type": "string" }, "minItems": 1, "examples": [["column_a", "column_b"]] }
        ]
      }
    }
    ```

5.  **Be Explicit About `required` Fields:**
    Clearly listing `required` fields helps LLMs understand the minimal configuration needed for a valid schema.

6.  **Avoid Redundancy (Within Schema):**
    While descriptions are good, avoid repeating information that is explicitly conveyed by the schema structure itself (e.g., don't say "this is a string type" if `type: "string"` is already present, unless adding further nuance).

7.  **Guidance for `additionalProperties: false`:**
    Explain that this strictness prevents invalid or unexpected fields, reinforcing the contract.

**Example of Enhanced Description for an LLM:**

Consider a simple `width` parameter for a padding operation:

```json
"width": {
  "type": "integer",
  "description": "LLM agent: This is the minimum total width for the resulting padded column name. For example, if 'column' has length 5 and width is 10, it will be padded with 5 characters. Must be a positive integer. (e.g., `width: 10`)"
}
```

By adhering to these practices, we ensure that our JSON Schemas are not just validation rules, but also powerful communication tools that enable more intelligent and reliable automation with LLMs.

### Phase 6: Validation and Testing: Ensuring Schema Integrity

A JSON Schema is only as good as its ability to correctly validate and invalidate data. Rigorous validation and testing are essential to ensure the schema behaves as expected and to catch any errors or ambiguities in its definition.

**Your Goal:** To establish a process for programmatically validating JSON Schemas and writing automated tests to verify their correctness.

**Action Steps:**

1.  **Schema Linting and Basic Validation:**
    Before even attempting to test against data, ensure your schema itself is valid JSON Schema.
    *   **Tools:** Use online JSON Schema validators (e.g., [JSON Schema Validator](https://www.jsonschemavalidator.net/)) or command-line tools to check for syntactic correctness against the specified draft (`draft-07`).
    *   **Process:** After making significant changes or creating a new schema, run it through a linter to catch basic structural errors.

2.  **Programmatic Validation in Python:**
    The `jsonschema` library is the de-facto standard for validating JSON data against a schema in Python. This is invaluable for:
    *   **Pipeline Input Validation:** Ensuring that incoming `PipelineStep` configurations (e.g., from a JSON file or API) conform to the expected structure before processing.
    *   **Automated Testing:** Creating unit tests for your schemas.

    **Example Python Setup:**

    ```python
    import json
    import os
    from jsonschema import validate, ValidationError, RefResolver

    def load_schema(schema_path: str, base_uri: str = None) -> dict:
        """Loads a JSON schema from a file."""
        with open(schema_path, 'r') as f:
            schema = json.load(f)
        if base_uri:
            # Set the base URI for resolving relative references within the schema
            schema['$id'] = base_uri + os.path.basename(schema_path)
        return schema

    def validate_data(data: dict, schema: dict, resolver: RefResolver = None):
        """Validates data against a given schema."""
        try:
            validate(instance=data, schema=schema, resolver=resolver)
            print("Validation successful!")
            return True
        except ValidationError as e:
            print(f"Validation failed:\n{e.message}")
            # print(f"Path: {e.path}")
            # print(f"Validator: {e.validator} - {e.validator_value}")
            return False
    ```

3.  **Unit Testing Schemas with Pytest:**
    Write dedicated unit tests for each schema file to ensure it correctly validates valid data instances and rejects invalid ones.

    *   **Test Structure:**
        *   Load the schema under test (e.g., `ColumnStringSchema.json`).
        *   Load any dependent schemas (`Base.json`) and set up a `RefResolver` to handle `$ref` links correctly.
        *   Define test cases:
            *   **Valid Cases:** JSON payloads that *should* pass validation.
            *   **Invalid Cases:** JSON payloads that *should* fail validation, specifically testing boundary conditions, missing required fields, incorrect types, and invalid enum values.

    **Example Pytest (Conceptual):**

    ```python
    import pytest
    import json
    import os
    from jsonschema import validate, ValidationError, RefResolver

    # Assuming schemas are in dataProcessing/Schemas/
    SCHEMA_DIR = os.path.join(os.path.dirname(__file__), '../../dataProcessing/Schemas')
    BASE_URI = "https://example.com/schemas/" # Matches the $id in schemas

    @pytest.fixture(scope="module")
    def schema_resolver():
        """Creates a RefResolver to resolve local schema references."""
        # This points the resolver to where our schemas are located
        base_path = os.path.abspath(SCHEMA_DIR)
        return RefResolver(base_uri=BASE_URI, referrer=None, store={
            BASE_URI + "step.base.json": json.load(open(os.path.join(base_path, "Base.json"))),
            # Add other schemas your ColumnStringSchema might reference directly
            # e.g., for prototypes or common definitions
            BASE_URI + "step.columnstring.json": json.load(open(os.path.join(base_path, "ColumnStringSchema.json"))),
            # ... any other schemas needed ...
        })

    @pytest.fixture(scope="module")
    def column_string_schema(schema_resolver):
        """Loads the ColumnStringSchema for testing."""
        return json.load(open(os.path.join(SCHEMA_DIR, "ColumnStringSchema.json")))

    def test_column_string_valid_payload(column_string_schema, schema_resolver):
        """Test a valid ColumnString 'chain' operation."""
        valid_data = {
            "operation_family": "ColumnString",
            "method": "chain",
            "parameters": {
                "operations": [
                    {
                        "select": ["old_column_A", "OLD_Column_B"],
                        "apply": [
                            {"op": "strip"},
                            {"op": "lower"}
                        ]
                    },
                    {
                        "select": "all",
                        "apply": [
                            {"op": "replace", "kwargs": {"pat": "\\s+", "repl": "_", "regex": True}}
                        ]
                    }
                ]
            }
        }
        try:
            validate(instance=valid_data, schema=column_string_schema, resolver=schema_resolver)
        except ValidationError as e:
            pytest.fail(f"Valid data failed validation: {e.message}")

    def test_column_string_invalid_op_name(column_string_schema, schema_resolver):
        """Test an invalid operation name should fail."""
        invalid_data = {
            "operation_family": "ColumnString",
            "method": "chain",
            "parameters": {
                "operations": [
                    {
                        "select": "all",
                        "apply": [{"op": "invalid_op", "kwargs": {}}]
                    }
                ]
            }
        }
        with pytest.raises(ValidationError):
            validate(instance=invalid_data, schema=column_string_schema, resolver=schema_resolver)

    def test_column_string_missing_required_param(column_string_schema, schema_resolver):
        """Test missing required parameter for 'replace' op should fail."""
        invalid_data = {
            "operation_family": "ColumnString",
            "method": "chain",
            "parameters": {
                "operations": [
                    {
                        "select": "all",
                        "apply": [{"op": "replace", "kwargs": {"repl": "_"}}] # 'pat' is missing
                    }
                ]
            }
        }
        with pytest.raises(ValidationError):
            validate(instance=invalid_data, schema=column_string_schema, resolver=schema_resolver)
    ```
    *   **RefResolver:** This is critical for schemas that use `$ref` to other schemas (like `Base.json`). The `RefResolver` tells the validator where to find those referenced schemas.

4.  **Integration into CI/CD:**
    Once automated tests are in place, integrate them into your Continuous Integration/Continuous Deployment (CI/CD) pipeline. This ensures that any change to a schema (or to the code that generates/consumes JSON payloads) is automatically validated, preventing regressions and maintaining schema integrity.

By implementing these validation and testing practices, you ensure that your JSON Schemas are not just well-designed on paper, but also robust and reliable in practice.
