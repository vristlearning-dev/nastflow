# PyNast/NastFlow/tests/test_engine_e2e.py
from venv import logger
import pytest
import json
import os
import pandas as pd
from typing import Dict, Any

from ..schemas.graph import PipelineSpec, StepNode
from ..core.registry import TransformationRegistryManager
from ..operations.transform import DataTransformHandler, DATA_TRANSFORM_REGISTRY
from ..operations.io import DataIOHandler, DATA_IO_REGISTRY
from ..engine import NastFlowEngine

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)


logger = logging.getLogger(__name__)


# Helper to get absolute path of fixtures
FIXTURE_DIR = os.path.dirname(__file__) + "/fixtures"

def load_pipeline_spec_from_json(filename: str, replacements: Dict[str, str]) -> PipelineSpec:
    """Loads a JSON spec and injects dynamic paths."""
    path = os.path.join(FIXTURE_DIR, filename)
    with open(path, "r") as f:
        content = f.read()
    
    # Simple template substitution
    for key, value in replacements.items():
        content = content.replace(f"{{{key}}}", value.replace("\\", "/")) # Fix windows paths
        
    data = json.loads(content)
    
    # Convert dictionaries to StepNode objects
    steps = [
        StepNode(
            node_id=s["node_id"],
            transform_ref=s["transform_ref"],
            input_bindings=s["input_bindings"],
            static_config=s["static_config"]
        ) for s in data["steps"]
    ]
    
    return PipelineSpec(
        pipeline_id=data["pipeline_id"],
        version=data["version"],
        steps=steps
    )

def test_nastflow_engine_json_e2e():
    """
    Verifies the full lifecycle using real DataIO and Transform handlers
    loaded from a JSON definition.
    """
    logger.info("Starting JSON E2E Test...")
    df = pd.read_csv("PyNast/NastFlow/tests/fixtures/test_data.csv")
    print("Original data\n", df)
    

    # 1. Setup Registry with Real Handlers
    registry = TransformationRegistryManager()
    
    # Register DataIO (for read_csv)
    io_handler = DataIOHandler(DATA_IO_REGISTRY)
    registry.register("DataIO", io_handler)
    
    # Register DataTransform (for dropna, rename)
    transform_handler = DataTransformHandler(DATA_TRANSFORM_REGISTRY)
    registry.register("DataTransform", transform_handler)
    
    # 2. Initialize Engine
    engine = NastFlowEngine(registry)
    
    # 3. Load Spec from JSON
    # Resolve absolute path for the test CSV
    csv_path = os.path.abspath(os.path.join(FIXTURE_DIR, "test_data.csv"))
    
    spec = load_pipeline_spec_from_json(
        "test_pipeline.json", 
        replacements={"TEST_CSV_PATH": csv_path}
    )
    
    # 4. Execute
    store = engine.execute_pipeline(spec)
    
    # 5. Assertions
    
    # Check Load
    df_load = store.get_data("load_data")
    assert len(df_load) == 4
    
    # Check Clean
    df_clean = store.get_data("clean_data")
    assert len(df_clean) == 3
    
    # Check Rename (Final)
    df_final = store.get_data("rename_cols")
    assert "points" in df_final.columns
    assert df_final.iloc[0]["points"] == 10
    
    print("\nJSON E2E Test Passed Successfully!")
    print("Final Result Head:")
    print(df_final.head())
    
    

if __name__ == "__main__":
    test_nastflow_engine_json_e2e()