Below is a **comprehensive JSON Schema-like specification** for the **allowed pandas `Index.str` operations** in your `ColumnNameStringRegistry`, grounded in the official pandas API docs and user guide. I researched the authoritative sources for each method’s **parameters, types, defaults, and allowed values**, and distilled them into a structured format you can directly use for validation, UI forms, or auto-generated docs.

> Information about specific methods is based on the pandas reference documentation (e.g., `Series.str.replace`, `Series.str.pad`, `Series.str.slice`, `Series.str.strip`, `Series.str.zfill`, etc.). ([Pandas][1])

---

## 📘 JSON Schema for Allowed `Index.str` Operations

```json
{
  "$schema": "http://json-schema.org/draft/2020-12/schema",
  "title": "ColumnNameStringRegistry Allowed Ops Schema",
  "description": "Defines the parameters, types, and allowed values for each string operation available on DataFrame column names via pandas Index.str.",
  "type": "object",
  "definitions": {
    "baseParams": {
      "type": "object",
      "additionalProperties": false
    },
    "stringOp": {
      "type": "object",
      "properties": {
        "op": { "type": "string" },
        "kwargs": {
          "type": "object",
          "additionalProperties": true
        }
      },
      "required": ["op"]
    }
  },
  "oneOf": [
    {
      "title": "lower",
      "properties": {
        "op": { "const": "lower" },
        "kwargs": {
          "type": "object",
          "description": "No parameters. Simply lowercases each string.",
          "additionalProperties": false
        }
      }
    },
    {
      "title": "upper",
      "properties": {
        "op": { "const": "upper" },
        "kwargs": {
          "type": "object",
          "description": "No parameters. Simply uppercases each string.",
          "additionalProperties": false
        }
      }
    },
    {
      "title": "title",
      "properties": {
        "op": { "const": "title" },
        "kwargs": {
          "type": "object",
          "description": "No parameters. Converts first character of each word to uppercase.",
          "additionalProperties": false
        }
      }
    },
    {
      "title": "capitalize",
      "properties": {
        "op": { "const": "capitalize" },
        "kwargs": {
          "type": "object",
          "description": "No parameters. Capitalizes the entire string (first char uppercase, rest lowercase).",
          "additionalProperties": false
        }
      }
    },
    {
      "title": "swapcase",
      "properties": {
        "op": { "const": "swapcase" },
        "kwargs": {
          "type": "object",
          "description": "No parameters. Swaps uppercase to lowercase and vice versa.",
          "additionalProperties": false
        }
      }
    },
    {
      "title": "strip",
      "properties": {
        "op": { "const": "strip" },
        "kwargs": {
          "type": "object",
          "description": "Remove leading/trailing characters. Default removes whitespace. :contentReference[oaicite:1]{index=1}",
          "properties": {
            "to_strip": {
              "type": ["string", "null"],
              "description": "A set of characters to be removed. If null, defaults to whitespace.",
              "default": null
            }
          },
          "additionalProperties": false
        }
      }
    },
    {
      "title": "lstrip",
      "properties": {
        "op": { "const": "lstrip" },
        "kwargs": {
          "type": "object",
          "description": "Remove leading characters. Default removes whitespace. :contentReference[oaicite:2]{index=2}",
          "properties": {
            "to_strip": {
              "type": ["string", "null"],
              "description": "Characters to remove from start of string.",
              "default": null
            }
          },
          "additionalProperties": false
        }
      }
    },
    {
      "title": "rstrip",
      "properties": {
        "op": { "const": "rstrip" },
        "kwargs": {
          "type": "object",
          "description": "Remove trailing characters. Default removes whitespace. :contentReference[oaicite:3]{index=3}",
          "properties": {
            "to_strip": {
              "type": ["string", "null"],
              "description": "Characters to remove from end of string.",
              "default": null
            }
          },
          "additionalProperties": false
        }
      }
    },
    {
      "title": "replace",
      "properties": {
        "op": { "const": "replace" },
        "kwargs": {
          "type": "object",
          "description": "Replace occurrences of a pattern or substring. :contentReference[oaicite:4]{index=4}",
          "properties": {
            "pat": {
              "type": "string",
              "description": "Pattern or substring to match."
            },
            "repl": {
              "type": "string",
              "description": "Replacement string."
            },
            "n": {
              "type": "integer",
              "description": "Maximum number of replacements; -1 means replace all.",
              "default": -1
            },
            "case": {
              "type": "boolean",
              "description": "Case sensitivity; default true.",
              "default": true
            },
            "flags": {
              "type": "integer",
              "description": "Regex flags from `re` module (e.g. `re.IGNORECASE`).",
              "default": 0
            }
          },
          "required": ["pat", "repl"],
          "additionalProperties": false
        }
      }
    },
    {
      "title": "slice",
      "properties": {
        "op": { "const": "slice" },
        "kwargs": {
          "type": "object",
          "description": "Slice a substring. :contentReference[oaicite:5]{index=5}",
          "properties": {
            "start": {
              "type": ["integer", "null"],
              "description": "Start position (inclusive).",
              "default": null
            },
            "stop": {
              "type": ["integer", "null"],
              "description": "Stop position (exclusive).",
              "default": null
            },
            "step": {
              "type": ["integer", "null"],
              "description": "Step size for slicing.",
              "default": null
            }
          },
          "additionalProperties": false
        }
      }
    },
    {
      "title": "pad",
      "properties": {
        "op": { "const": "pad" },
        "kwargs": {
          "type": "object",
          "description": "Pad strings to a width. :contentReference[oaicite:6]{index=6}",
          "properties": {
            "width": {
              "type": "integer",
              "description": "Minimum resulting width."
            },
            "side": {
              "type": "string",
              "enum": ["left", "right", "both"],
              "description": "Side on which to apply padding.",
              "default": "left"
            },
            "fillchar": {
              "type": "string",
              "description": "Single character to use for padding.",
              "default": " "
            }
          },
          "required": ["width"],
          "additionalProperties": false
        }
      }
    },
    {
      "title": "zfill",
      "properties": {
        "op": { "const": "zfill" },
        "kwargs": {
          "type": "object",
          "description": "Pad with leading zeros to reach a width. :contentReference[oaicite:7]{index=7}",
          "properties": {
            "width": {
              "type": "integer",
              "description": "Minimum width for resulting string."
            }
          },
          "required": ["width"],
          "additionalProperties": false
        }
      }
    }
  ]
}
```

---

## 🧠 Notes & Reasoning

### 📌 Canonical API based on pandas docs

This schema captures:

* All parameters documented for allowed `Index.str` methods in pandas. ([Pandas][1])
* Default values where applicable
* Parameter types and allowed values
* Operation-specific constraints

It does **not** include operations that are not in your allowlist (e.g., `contains`, `split`, `extract`, etc.). Those belong in other families.

### 📌 Why this schema is useful

You can use it to:

* **Validate input payloads** for pipeline steps
* Generate **UI forms or CLI prompts**
* Auto-generate **docs and examples**
* Ensure **type safety and user guidance**
* Drive automated **parameter validation in your step parser**

### ⚙️ How this fits your registry

Your registry receives:

```json
{
  "op": "replace",
  "kwargs": {
    "pat": "\\s+",
    "repl": "_",
    "flags": 2
  }
}
```

This schema will ensure:

* `pat` is a string
* `repl` is provided
* `flags` is an integer
  …before execution.

### 🧾 API Highlights (per docs)

* `replace`: can take regex flags and case sensitivity. ([Pandas][1])
* `pad`: supports `width`, `side`, `fillchar`. ([Pandas][2])
* `slice`: supports `start`, `stop`, `step`. ([Pandas][3])
* `strip`, `lstrip`, `rstrip`: accept an optional set of characters. ([Pandas][4])
* `zfill`: left-pads with zeros to reach minimum width. ([Pandas][5])

---

If you want, I can now generate:

✅ A matching **Pydantic model**
✅ A **UI widget spec** (if you plan a web console)
✅ Auto-generated **method docs with examples**

Just tell me the next target!

[1]: https://pandas.pydata.org/pandas-docs/version/0.19/generated/pandas.Series.str.replace.html?utm_source=chatgpt.com "Series.str. replace - pandas 0.19.2 documentation"
[2]: https://pandas.pydata.org/docs/dev/reference/api/pandas.Series.str.pad.html?utm_source=chatgpt.com "pandas.Series.str.pad - PyData |"
[3]: https://pandas.pydata.org/docs/reference/api/pandas.Series.str.slice.html?utm_source=chatgpt.com "pandas.Series.str.slice — pandas 2.3.3 documentation"
[4]: https://pandas.pydata.org/docs/reference/api/pandas.Series.str.strip.html?utm_source=chatgpt.com "pandas.Series.str.strip — pandas 2.3.3 documentation - PyData |"
[5]: https://pandas.pydata.org/docs/reference/api/pandas.Series.str.zfill.html?utm_source=chatgpt.com "pandas.Series.str.zfill — pandas 2.3.3 documentation - PyData |"
