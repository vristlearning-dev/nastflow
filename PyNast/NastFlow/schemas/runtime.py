# In PyNast/NastFlow/schemas/runtime.py
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from .graph import StepNode

def _generate_hex_uuid():
    """Helper to generate a default UUID hex string."""
    import uuid
    return uuid.uuid4().hex

def _get_current_utc_timestamp():
    """Helper to get a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)

@dataclass
class ExecutionPlan:
    """
    Phase 2: The Executable Binary
    
    Represents the 'Frozen Reality' of what will happen. It contains the 
    topologically sorted list of nodes, ensuring a deterministic execution order.
    """
    plan_id: str = field(default_factory=_generate_hex_uuid)
    """Unique ID for this specific compilation/plan."""
    
    ordered_nodes: List[StepNode] = field(default_factory=list)
    """The Topologically Sorted list of nodes. The Executor iterates this list."""
    
    creation_time: datetime = field(default_factory=_get_current_utc_timestamp)
    """When this plan was compiled."""

@dataclass
class ExecutionContext:
    """
    Phase 3: Runtime (The Global Environment)
    
    Holds read-only data that every step might need but shouldn't own. 
    Injected into every operation to allow for logging, auditing, and lineage tracking.
    """
    run_id: str
    """Unique ID for this specific execution run."""
    
    user_id: str
    """The ID of the user who triggered the execution."""
    
    project_id: str
    """The project context for the execution."""
    
    timestamp: datetime = field(default_factory=_get_current_utc_timestamp)
    """When the execution started."""
    
    global_config: Dict[str, Any] = field(default_factory=dict)
    """System-wide configuration flags or environment variables."""

@dataclass
class Artifact:
    """
    Phase 3: Runtime (The Data Packet)
    
    Wraps the actual data moving between steps. Allows the ArtifactStore to 
    validate types and track lineage automatically.
    """
    producer_step_id: str
    """The ID of the step that created this data."""
    
    data: Any
    """The actual payload (e.g., pandas DataFrame, JSON dict)."""
    
    meta_type: str
    """Type descriptor (e.g., 'pandas.DataFrame', 'int', 'json')."""
    
    schema_snapshot: Optional[Dict[str, Any]] = None
    """A lightweight summary of the data structure (cols, dtypes) for validation."""
