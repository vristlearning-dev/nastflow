from typing import Optional, Dict, Any, List
import uuid
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class MetaData(BaseModel):
    model_config = ConfigDict(extra='forbid')


class TimingMetadata(MetaData):
    """
    Tracks timing information for request execution.
    Use when you need latency measurement or runtime profiling.
    """
    created_at: datetime = Field(default_factory=datetime.utcnow)
    execution_start_ms: Optional[int] = None
    execution_end_ms: Optional[int] = None
    execution_time_ms: Optional[int] = None



class SystemMetadata(MetaData):
    """System-level runtime context."""
    server_host: str = Field(..., description="Hostname or node processing the request.")
    environment: str = Field(default="production", description="Runtime environment (e.g., dev, prod).")
    version: str = Field(..., description="Application version deployed.")


class DataLineageMetadata(MetaData):
    """
    Describes the data provenance and transformation chain.
    Use when results depend on datasets, ETL operations, or 
    traceable pipelines.
    """
    data_sources: Optional[List[str]] = Field(default_factory=list # type:ignore
                                              )
    transformation_steps: Optional[List[str]] = Field(default_factory=list # type:ignore
                                                      )
    record_count: Optional[int] = None

class AgentMetadata(MetaData):
    """
    Provides information about the autonomous or analytical agent
    responsible for executing the request.
    Use in agentic or ML-based workflows.
    """
    agent_name: Optional[str] = None
    agent_run_id: Optional[str] = None
    model_version: Optional[str] = None

class EnvironmentMetadata(MetaData):
    """
    Describes the execution environment and deployment context.
    Use when the response may differ across environments.
    """
    environment: Optional[str] = Field(default="production")
    backend_version: Optional[str] = Field(default="1.0")
    api_version: Optional[str] = Field(default="1.0")
    node_id: Optional[str] = None


class DataMetadata(MetaData):
    """Metadata about the processed data or dataset."""
    dataset_name: Optional[str] = Field(None, description="Name of the dataset processed.")
    record_count: Optional[int] = Field(None, description="Number of records returned or processed.")
    schema_version: Optional[str] = Field(None, description="Version of data schema or model.")


class PerformanceMetadata(MetaData):
    """Execution performance metrics."""
    execution_time_ms: Optional[int] = Field(None, description="Total execution time for the operation.")
    memory_used_mb: Optional[float] = Field(None, description="Memory usage during computation.")
    cpu_time_ms: Optional[int] = Field(None, description="CPU time consumed during processing.")


class PipelineMetadata(MetaData):
    """Metadata about the analytical pipeline or workflow."""
    pipeline_id: Optional[str] = Field(None, description="Unique identifier for the data pipeline.")
    pipeline_stage: Optional[str] = Field(None, description="Current stage of the pipeline.")
    operator: Optional[str] = Field(None, description="User or service that executed the pipeline.")


class DiagnosticMetadata(MetaData):
    """
    Carries additional non-fatal warnings and trace information.
    Use in debug or observability layers to provide visibility 
    into the response pipeline.
    """
    warnings: Optional[List[str]] = Field(default_factory=list # type: ignore
    )
    trace: Optional[Dict[str, Any]] = Field(default_factory=dict # type: ignore
    )




class ResponseMetadata(BaseModel):
    """
    Standardized metadata for the response, retained from the original design.
    This is part of the contract with the client.
    """
    correlation_id: str = Field(
        ...,
        description="ID of the pipeline associated with the response."
    )

    action_name: str = Field(..., description="The name of the action requested by the client")


    profile_name: str = Field(..., description="The response profile used for this response.")

    next_action: Optional[str] = Field(
        None,
        description="The next action the client should take, if any."
    )
    
    api_version: Optional[str] = Field(
        "1.0",
        description="Version of the API."
    )



class ResponseMetadataEx(MetaData):
    """
    The composite metadata container that aggregates all sub-metadata.
    All components are optional and pluggable. This allows flexible
    enrichment without breaking contracts.

    Examples:
        - For lightweight APIs: only TimingMetadata
        - For analytics: include DataLineage + Performance
        - For agentic systems: include AgentMetadata + Diagnostics
    """

    request_id: UUID = Field(default_factory=uuid4)
    pipeline_id: Optional[str] = None
    session_id: Optional[str] = None

    timing: Optional[TimingMetadata] = None
    performance: Optional[PerformanceMetadata] = None
    data_lineage: Optional[DataLineageMetadata] = None
    agent: Optional[AgentMetadata] = None
    environment: Optional[EnvironmentMetadata] = None
    diagnostics: Optional[DiagnosticMetadata] = None
