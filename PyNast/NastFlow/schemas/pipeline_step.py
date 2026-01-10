# In PyNast/NastFlow/schemas/pipeline_step.py
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional
import uuid
from datetime import datetime, timezone

def _generate_hex_uuid():
    """Helper to generate a default UUID hex string."""
    return uuid.uuid4().hex
    
def _get_current_utc_timestamp():
    """Helper to get a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)

@dataclass
class PipelineStep:
    """
    Phase 1: Design Time (The Source Code)
    
    A self-contained, dataclass-based Virtual Data Model for a single pipeline step.
    It represents a single unit of work as defined by the user or UI.
    """
    # Step-specific, required fields (defined first)
    name: str # The display name of the step (e.g. "Clean Data")
    operation_family: str # The broad category of operation (e.g. "DataTransform")
    method: str # The specific method to execute (e.g. "filter")
    
    # Optional and default-providing fields
    description: Optional[str] = None # User-provided description/notes
    parameters: Dict[str, Any] = field(default_factory=dict) # Arguments for the operation
    
    # Metadata fields with default factories
    step_id: str = field(default_factory=_generate_hex_uuid) # Unique design-time identifier
    created_at: datetime = field(default_factory=_get_current_utc_timestamp)
    last_updated_at: datetime = field(default_factory=_get_current_utc_timestamp)
    is_active: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PipelineStep":
        """Class method to instantiate the dataclass from a dictionary."""
        # Ensure timestamps are datetime objects if they are strings
        for key in ['created_at', 'last_updated_at']:
            if key in data and isinstance(data[key], str):
                try:
                    # Handle ISO format with potential timezone
                    data[key] = datetime.fromisoformat(data[key].replace('Z', '+00:00'))
                except ValueError:
                    # Fallback or log warning if format is unexpected
                    pass
        return cls(**data)

    def to_dict(self) -> Dict[str, Any]:
        """Instance method to serialize the dataclass back to a dictionary."""
        # Convert datetime objects to ISO 8601 strings for JSON compatibility
        data = asdict(self)
        for key in ['created_at', 'last_updated_at']:
            if isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        return data

    def touch(self):
        """Updates the last_updated_at timestamp."""
        self.last_updated_at = _get_current_utc_timestamp()
