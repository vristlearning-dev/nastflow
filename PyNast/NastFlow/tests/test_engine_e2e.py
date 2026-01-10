# PyNast/NastFlow/tests/test_engine_e2e.py
import pytest
import json
import os
import pandas as pd
from typing import Dict, Any

from ..schemas.graph import PipelineSpec
from ..schemas.pipeline_step import PipelineStep
from ..core.planner import PipelineSpecPlanner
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

def load_pipeline_spec_from_json(filename: str) -> PipelineSpec:
    """Loads a JSON spec, parses into PipelineSteps, and compiles to PipelineSpec."""
    path = os.path.join(FIXTURE_DIR, filename)
    
    if not os.path.exists(path):
        raise FileNotFoundError(f"Pipeline fixture not found at: {path}")

    with open(path, "r") as f:
        content = f.read()
    
    # We allow simple path substitution if needed, but primarily rely on the 
    # command tool to have pre-synced a valid JSON.
    # If the JSON contains {TEST_CSV_PATH}, we replace it with the absolute path to test_data.csv
    csv_path = os.path.abspath(os.path.join(FIXTURE_DIR, "test_data.csv")).replace("\\", "/")
    content = content.replace("{TEST_CSV_PATH}", csv_path)
        
    data = json.loads(content)
    
    # 1. Deserialize JSON to Design-Time Objects (PipelineStep)
    # matching the schema expected by PipelineStep.from_dict
    design_steps = [PipelineStep.from_dict(s) for s in data["steps"]]
    
    # 2. Use Planner to Compile to IR (PipelineSpec)
    # This automatically links steps linearly
    planner = PipelineSpecPlanner()
    spec = planner.generate_spec(
        steps=design_steps,
        pipeline_id=data.get("pipeline_id", "test_pipeline"),
        version=data.get("version", 1)
    )
    
    return spec

def test_nastflow_engine_smoke():
    """
    Dynamic Smoke Test.
    Verifies that ANY provided 'test_pipeline.json' can be:
    1. Loaded & Compiled
    2. Executed without error
    3. Produces artifacts for all steps
    """
    logger.info("Starting Dynamic Engine Smoke Test...")

    # 1. Setup Registry with Real Handlers
    registry = TransformationRegistryManager()
    
    # Register DataIO
    io_handler = DataIOHandler(DATA_IO_REGISTRY)
    registry.register("DataIO", io_handler)
    
    # Register DataTransform
    transform_handler = DataTransformHandler(DATA_TRANSFORM_REGISTRY)
    registry.register("DataTransform", transform_handler)
    
    # 2. Initialize Engine
    engine = NastFlowEngine(registry)
    
    # 3. Load Spec from JSON (The command tool syncs this file)
    spec = load_pipeline_spec_from_json("test_pipeline.json")
    
    logger.info(f"Loaded Pipeline ID: {spec.pipeline_id} with {len(spec.steps)} steps.")
    
    # 4. Execute
    store = engine.execute_pipeline(spec)
    
    # 5. Dynamic Assertions (Smoke Test)
    logger.info("Verifying execution integrity...")
    
    # Assertion A: Check History
    history = engine.get_execution_history()
    assert len(history) > 0, "Engine history should record the run."
    last_run = history[-1]
    assert last_run["status"] == "SUCCESS", f"Execution failed. Status: {last_run['status']}"
    
    # Assertion B: Check Artifact Existence for EVERY step
    for step in spec.steps:
        step_id = step.node_id
        
        # Verify artifact exists in store
        assert store.exists(step_id), f"Artifact missing for step: {step_id}"
        
        # Verify artifact is not None (unless expected, but for now we assume data flows)
        data = store.get_data(step_id)
        assert data is not None, f"Artifact data is None for step: {step_id}"
        
        # Verify type (Basic check)
        logger.info(f"Step '{step_id}' produced: {type(data).__name__}")
        if isinstance(data, pd.DataFrame):
            logger.info(f" - Shape: {data.shape}")
            
    # 6. Dump Artifacts for Inspection (Debugging)
    debug_dir = os.path.join(os.path.dirname(__file__), "debug")
    engine.dump_artifacts(store, debug_dir)
    logger.info(f"Artifacts dumped to: {debug_dir}")
    
    print("\n✅ Smoke Test Passed Successfully!")
    print(f"Pipeline '{spec.pipeline_id}' executed {len(spec.steps)} steps.")

if __name__ == "__main__":
    test_nastflow_engine_smoke()
