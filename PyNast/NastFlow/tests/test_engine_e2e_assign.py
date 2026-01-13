import pytest
import json
import os
import pandas as pd
from typing import Dict, Any, List

import logging

# Ensure logging is configured to see output during tests
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)

# --- Project-specific imports (adjust as necessary based on your project structure) ---
from PyNast.NastFlow.schemas.graph import PipelineSpec
from PyNast.NastFlow.schemas.pipeline_step import PipelineStep
from PyNast.NastFlow.core.planner import PipelineSpecPlanner
from PyNast.NastFlow.core.registry import TransformationRegistryManager
from PyNast.NastFlow.engine import NastFlowEngine

# Handlers and their registries (need to import all handlers that might be used in the E2E test)
from PyNast.NastFlow.operations.io import DataIOHandler, DATA_IO_REGISTRY
from PyNast.NastFlow.operations.transform import DataTransformHandler, DATA_TRANSFORM_REGISTRY
from PyNast.NastFlow.operations.column_index import ColumnIndexHandler # This handler was added recently


# Helper to get absolute path of fixtures
FIXTURE_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "fixtures"))

def load_pipeline_spec_from_json_for_assign(filename: str) -> PipelineSpec:
    """
    Loads a JSON pipeline specification, performs path substitutions,
    and compiles it into a PipelineSpec object for testing assign functionality.
    """
    path = os.path.join(FIXTURE_DIR, filename)
    
    if not os.path.exists(path):
        raise FileNotFoundError(f"Pipeline fixture not found at: {path}")

    with open(path, "r") as f:
        content = f.read()
    
    # Replace placeholder with absolute path to test_data.csv
    csv_path = os.path.abspath(os.path.join(FIXTURE_DIR, "test_data.csv"))
    content = content.replace("{TEST_CSV_PATH}", csv_path)
        
    data = json.loads(content)
    
    design_steps = [PipelineStep.from_dict(s) for s in data["steps"]]
    
    planner = PipelineSpecPlanner()
    spec = planner.generate_spec(
        steps=design_steps,
        pipeline_id=data.get("pipeline_id", "test_assign_pipeline"),
        version=data.get("version", 1)
    )
    
    return spec

def assert_assign_success(df_before: pd.DataFrame, df_after: pd.DataFrame, assign_params: Dict[str, Any]):
    """
    Helper to assert the correctness of an 'assign' operation within an E2E test.
    This checks for column existence and value correctness.
    """
    logger.info(f"  - Verifying assign for columns: {list(assign_params.keys())}")

    # 1. Check if assigned columns exist in the df_after
    for col_name in assign_params.keys():
        assert col_name in df_after.columns, f"Assigned column '{col_name}' not found in df_after."
    
    # 2. Check that original columns are preserved (unless overwritten by assign_params)
    for col_name in df_before.columns:
        if col_name not in assign_params: # Only check if not explicitly overwritten by assign
            assert col_name in df_after.columns, f"Original column '{col_name}' missing from df_after."

    # 3. Check values for new columns (simple cases: literal and basic expression)
    # This requires knowing the original data, which is available in df_before
    for col_name, value_expr in assign_params.items():
        if isinstance(value_expr, (int, float, bool, str)): # Literal assignment
            assert (df_after[col_name] == value_expr).all(), f"Literal value for '{col_name}' mismatch."
        elif isinstance(value_expr, str) and '+' in value_expr: # Basic expression like "col_A + col_B"
            parts = value_expr.split('+')
            try:
                col1 = parts[0].strip()
                col2 = parts[1].strip()
                # Ensure the original columns are numeric for this test
                if col1 in df_before.columns and col2 in df_before.columns:
                    expected_series = df_before[col1] + df_before[col2]
                    pd.testing.assert_series_equal(df_after[col_name], expected_series, check_names=False,
                                                   err_msg=f"Expression for '{col_name}' mismatch.")
            except IndexError:
                 logger.warning(f"Complex expression '{value_expr}' for '{col_name}' not fully validated by simple assertion.")
        elif isinstance(value_expr, str) and '*' in value_expr: # Basic expression like "col_A * 2"
            parts = value_expr.split('*')
            try:
                col1 = parts[0].strip()
                factor = float(parts[1].strip())
                if col1 in df_before.columns:
                    expected_series = df_before[col1] * factor
                    pd.testing.assert_series_equal(df_after[col_name], expected_series, check_names=False,
                                                   err_msg=f"Expression for '{col_name}' mismatch.")
            except (ValueError, IndexError):
                logger.warning(f"Complex expression '{value_expr}' for '{col_name}' not fully validated by simple assertion.")


    # 4. Row count should remain the same for assign
    assert len(df_before) == len(df_after), "Row count changed during assign operation."

    logger.info(f"  - Successfully verified assign operation for columns: {list(assign_params.keys())}")


def test_nastflow_engine_e2e_assign_dynamic():
    """
    End-to-end test that dynamically checks 'assign' operations within a pipeline.
    This test loads 'test_pipeline_assign.json' which includes an 'assign' step.
    """
    logger.info("\nStarting Dynamic E2E Test for 'assign' operations...")

    # 1. Setup Registry with Real Handlers
    registry = TransformationRegistryManager()
    
    io_handler = DataIOHandler(DATA_IO_REGISTRY)
    registry.register("DataIO", io_handler)
    
    transform_handler = DataTransformHandler(DATA_TRANSFORM_REGISTRY)
    registry.register("DataTransform", transform_handler)

    # Register ColumnIndexHandler as well, as it's used in the example pipeline
    column_index_handler = ColumnIndexHandler()
    registry.register("ColumnIndex", column_index_handler)

    # 2. Initialize Engine
    engine = NastFlowEngine(registry)
    
    # 3. Load Spec from JSON (designed for assign testing)
    spec = load_pipeline_spec_from_json_for_assign("test_pipeline_assign.json")
    
    logger.info(f"Loaded Pipeline ID: {spec.pipeline_id} with {len(spec.steps)} steps.")
    
    # 4. Execute
    store = engine.execute_pipeline(spec)
    
    # 5. Dynamic Assertions (Smoke Test + Assign-specific verification)
    logger.info("Verifying execution integrity and assign operations...")
    
    history = engine.get_execution_history()
    assert len(history) > 0, "Engine history should record the run."
    last_run = history[-1]
    assert last_run["status"] == "SUCCESS", f"Execution failed. Status: {last_run['status']}. Error: {last_run.get('error_message', 'No error message.')}"
    
    # Iterate through steps to find and verify 'assign' operations
    df_current = None # Holds the DataFrame after the previous step
    for i, step in enumerate(spec.steps):
        step_id = step.node_id
        df_after_step = store.get_data(step_id)
        assert df_after_step is not None, f"Artifact data is None for step: {step_id}"

        if step.handler == "DataTransform" and step.method == "assign":
            # This is an assign step, get the df_before from the previous step's output
            # For the first step, df_before would be None or the initial input
            if i == 0: # This case should ideally not happen for assign, as it needs an input df
                df_before_assign = None 
            else:
                df_before_assign = store.get_data(spec.steps[i-1].node_id)
            
            assert df_before_assign is not None, f"df_before for assign step {step_id} is None."
            
            assert_assign_success(df_before_assign, df_after_step, step.parameters)
        
        logger.info(f"Step '{step_id}' produced: {type(df_after_step).__name__}. Shape: {df_after_step.shape}")
            
    # 6. Dump Artifacts for Inspection (Debugging)
    debug_dir = os.path.join(os.path.dirname(__file__), "debug_assign_e2e")
    os.makedirs(debug_dir, exist_ok=True)
    engine.dump_artifacts(store, debug_dir)
    logger.info(f"Artifacts dumped to: {debug_dir}")
    
    print("\n✅ Dynamic E2E Assign Test Passed Successfully!")
    print(f"Pipeline '{spec.pipeline_id}' executed {len(spec.steps)} steps.")

if __name__ == "__main__":
    pytest.main([__file__])
