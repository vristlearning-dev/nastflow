# In PyNast/NastFlow/core/store.py
from typing import Any, Dict
import os
import json
import pandas as pd
import logging
from datetime import datetime
from PyNast.ResponseAdapter.registries.v2.base_registry_manager import BaseRegistryManager
from ..schemas.runtime import Artifact

logger = logging.getLogger(__name__)

class ArtifactStore(BaseRegistryManager[str, Artifact]):
    """
    Central repository for data (Artifacts) generated during pipeline execution.
    Extends BaseRegistryManager for thread-safe storage and retrieval.
    """

    def put(self, step_id: str, data: Any, meta_type: str = "auto") -> None:
        """
        Save data produced by a step.
        """
        if meta_type == "auto":
            meta_type = type(data).__name__

        artifact = Artifact(
            producer_step_id=step_id,
            data=data,
            meta_type=meta_type
        )
        
        self.register(step_id, artifact, replace=True)

    def get_data(self, step_id: str) -> Any:
        """
        Convenience method to retrieve just the data payload.
        """
        artifact = self.get(step_id)
        return artifact.data

    def dump_to_disk(self, output_dir: str, format: str = "csv") -> None:
        """
        Robustly serializes all stored artifacts with enriched metadata manifest.
        
        Args:
            output_dir: Target directory path.
            format: Preferred format for DataFrames ('csv', 'parquet', 'pickle'). 
        """
        os.makedirs(output_dir, exist_ok=True)
        manifest = {}
        timestamp_str = datetime.utcnow().isoformat()

        for step_id in self.list_all():
            artifact = self.get(step_id)
            safe_step_id = "".join(c if c.isalnum() else "_" for c in step_id)
            
            entry = {
                "producer_step_id": artifact.producer_step_id,
                "meta_type": artifact.meta_type,
                "python_type": type(artifact.data).__name__,
                "dump_timestamp": timestamp_str,
                "file": None,
                "profile": {},
                "status": "success"
            }

            try:
                # 1. Pandas DataFrame
                if isinstance(artifact.data, pd.DataFrame):
                    # --- Hygiene & Integrity Analysis ---
                    null_counts = artifact.data.isnull().sum().to_dict()
                    
                    # Generate a deterministic content signature
                    # hash_pandas_object returns a series of hashes (one per row), we sum them for a single int
                    try:
                        fingerprint = int(pd.util.hash_pandas_object(artifact.data).sum())
                    except Exception:
                        fingerprint = None # Fallback for unclonable types in cells

                    entry["profile"] = {
                        "rows": len(artifact.data),
                        "cols": len(artifact.data.columns),
                        "memory_bytes": int(artifact.data.memory_usage(deep=True).sum()),
                        "columns": list(artifact.data.columns),
                        "dtypes": {col: str(dtype) for col, dtype in artifact.data.dtypes.items()},
                        "hygiene": {
                            "null_counts": null_counts,
                            "has_nulls": any(v > 0 for v in null_counts.values())
                        },
                        "integrity": {
                            "fingerprint": fingerprint
                        }
                    }

                    # Serialize
                    if format == "parquet":
                        filename = f"{safe_step_id}.parquet"
                        filepath = os.path.join(output_dir, filename)
                        artifact.data.to_parquet(filepath, index=False)
                    elif format == "pickle":
                        filename = f"{safe_step_id}.pkl"
                        filepath = os.path.join(output_dir, filename)
                        artifact.data.to_pickle(filepath)
                    else: # csv (default)
                        filename = f"{safe_step_id}.csv"
                        filepath = os.path.join(output_dir, filename)
                        artifact.data.to_csv(filepath, index=False, errors='replace')
                    
                    entry["file"] = filename

                # 2. Pandas Series
                elif isinstance(artifact.data, pd.Series):
                    # Series Integrity
                    try:
                        fingerprint = int(pd.util.hash_pandas_object(artifact.data).sum())
                    except:
                        fingerprint = None

                    entry["profile"] = {
                        "rows": len(artifact.data),
                        "memory_bytes": int(artifact.data.memory_usage(deep=True)),
                        "dtype": str(artifact.data.dtype),
                        "name": str(artifact.data.name),
                        "integrity": { "fingerprint": fingerprint }
                    }
                    
                    filename = f"{safe_step_id}.csv"
                    filepath = os.path.join(output_dir, filename)
                    artifact.data.to_csv(filepath, header=True)
                    entry["file"] = filename

                # 3. JSON Serializable (Dict/List)
                elif isinstance(artifact.data, (dict, list)):
                    entry["profile"] = {
                        "length": len(artifact.data),
                        "type": "json_structure"
                    }
                    
                    filename = f"{safe_step_id}.json"
                    filepath = os.path.join(output_dir, filename)
                    with open(filepath, "w") as f:
                        json.dump(artifact.data, f, indent=2, default=str)
                    entry["file"] = filename

                # 4. Fallback (String Representation)
                else:
                    filename = f"{safe_step_id}.txt"
                    filepath = os.path.join(output_dir, filename)
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(str(artifact.data))
                    entry["file"] = filename
                    entry["note"] = "Serialized as string (unknown type)"

            except Exception as e:
                logger.warning(f"Failed to dump artifact '{step_id}': {e}")
                entry["status"] = "error"
                entry["error"] = str(e)

            manifest[step_id] = entry

        # Save Manifest
        with open(os.path.join(output_dir, "manifest.json"), "w") as f:
            json.dump(manifest, f, indent=2)