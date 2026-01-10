"""
PyNast.ResponseAdapter Response System Package
==============================

The `PyNast.ResponseAdapter` package is the core component responsible for transforming
internal service responses into client-facing `ClientResponse` objects based on
configurable `ResponseProfile`s. It implements the V2 Pydantic-Native Architecture,
emphasizing type-safety, modularity, and robust error handling.

Architectural Principles:
-------------------------
-   **Pydantic-Native**: Leverages Pydantic for declarative data contracts, validation,
    and serialization across all layers.
-   **Contract-Driven**: Strict interfaces and models ensure clear communication
    and predictable behavior between components.
-   **Modular & Decoupled**: Components are designed with single responsibilities
    and dependency injection for flexibility and testability.
-   **Robust Error Handling**: Features a comprehensive, composition-based exception
    framework for traceable and actionable error reporting.

Key Components & Sub-packages:
------------------------------
-   `adapter/`: Contains the high-level `ResponseAdapter` orchestration logic,
    the `ResponseAdapterContext` proxy (implementing `IAdapterInput`), and
    core component interfaces.
-   `builders/`: Defines the `ISectionBuilder` fluent interface and its implementations
    (e.g., `SyncBuilder`) for constructing individual `DisplaySection` models.
-   `models/`: Houses all Pydantic data contracts, including domain models,
    client-facing view models, internal DTOs, and `TaggedUnion`s (like `AnyDisplaySection`).
    This sub-package replaces the older `schemas/` and `sections/` directories.
-   `profiles/`: Manages `ResponseProfile` configurations, which dictate how
    internal responses are transformed into client views.
-   `resolvers/`: Provides logic for extracting specific data from the `IAdapterInput`
    proxy based on configuration.
-   `exceptions/`: Defines the custom exception hierarchy, including `ResponseException`
    and its specialized subclasses for granular error reporting.
-   `registries/`: Centralized, thread-safe registries for managing and retrieving
    various components (profiles, schemas, resolvers, transformers).

Working Mechanism:
------------------
The `ResponseAdapter` orchestrates a pipeline that:
1.  Receives an `IAdapterInput` proxy (wrapping an `InternalResponse`).
2.  Uses a `ProfileFetcher` to retrieve the relevant `ResponseProfile`.
3.  Employs a `DisplaySectionAssembler` to iterate through the profile's sections,
    configuring and reusing an `ISectionBuilder` instance for each.
4.  The `ISectionBuilder` resolves data, transforms it, merges it with view
    configuration, and builds a validated `AnyDisplaySection` model.
5.  A `ClientResponseDirector` then assembles these sections into a final
    `ClientResponse` object, handling success and error scenarios, and enriching
    metadata.

Version:
--------
__version__ = "2.0.0"
__author__ = "Manish Kumar"

"""

__version__ = "2.0.0"
__author__ = "Manish Kumar"


# You might choose to import key classes here for easier access, e.g.:
# from .adapter.adapter import ResponseAdapter
# from .adapter.interfaces import IAdapterInput
# from .builders.base_builder import ISectionBuilder
# from .models.unions import AnyDisplaySection
