# In PyNast/NastFlow/schemas/graph.py
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from .pipeline_step import PipelineStep

@dataclass
class StepNode:
    """
    Phase 2: Compilation & IR (The Intermediate Representation)
    
    The 'Graph Node'. It is the projected, immutable version of a PipelineStep.
    Optimized for graph algorithms and execution, stripping away UI concerns.
    """
    node_id: str
    """Immutable execution ID, typically derived from the step_id."""
    
    transform_ref: str
    """The resolved lookup key for the logic (e.g., 'DataTransform.filter')."""
    
    input_bindings: List[str] = field(default_factory=list)
    """Critical: Explicit list of upstream node_ids this step depends on."""
    
    static_config: Dict[str, Any] = field(default_factory=dict)
    """The frozen parameters from the PipelineStep, ready for execution."""

@dataclass
class PipelineSpec:
    """
    Phase 1/2 Bridge: The Source File
    
    A container to hold the entire 'program' (list of steps + metadata) 
    before it is compiled into an execution plan. Decouples the Django Model 
    from the processing engine.
    """
    pipeline_id: str
    """The unique ID of the pipeline entity."""
    
    steps: List[PipelineStep] = field(default_factory=list)
    """The raw list of design-time steps."""
    
    version: int = 1
    """Schema version for the pipeline definition."""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Additional context (e.g., author, created_at)."""
