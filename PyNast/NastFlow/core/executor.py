# In PyNast/NastFlow/core/executor.py
import logging
from typing import Any, Dict, Optional
import pandas as pd

from ..schemas.runtime import ExecutionPlan
from .store import ArtifactStore
from .registry import TransformationRegistryManager
from .interfaces import IPipelineOperation

logger = logging.getLogger(__name__)

class PipelineExecutor:
    """
    The Runtime Engine.
    
    Responsibilities:
    1. Iterate through the topologically sorted ExecutionPlan.
    2. Resolve inputs for each step from the ArtifactStore.
    3. Dispatch execution to the correct IPipelineOperation handler.
    4. Capture outputs and store them back in ArtifactStore.
    """

    def __init__(self, 
                 registry: TransformationRegistryManager,
                 store: Optional[ArtifactStore] = None):
        """
        Args:
            registry: The source of truth for step logic (Handlers).
            store: Optional pre-existing store. If None, creates a new one.
        """
        self.registry = registry
        self.store = store or ArtifactStore()

    def execute(self, plan: ExecutionPlan) -> ArtifactStore:
        """
        Run the execution plan.
        
        Args:
            plan: The compiled ExecutionPlan (Phase 2 artifact).
            
        Returns:
            The ArtifactStore containing all intermediate and final results.
        """
        logger.info(f"Starting execution of Plan ID: {plan.plan_id}")

        for step in plan.ordered_nodes:
            step_id = step.node_id
            logger.debug(f"Executing Step: {step_id} ({step.transform_ref})")

            try:
                # 1. Resolve Handler and Method
                # Expected format: "FamilyName.MethodName" (e.g., "DataTransform.filter")
                if "." not in step.transform_ref:
                    raise ValueError(f"Invalid transform_ref '{step.transform_ref}'. "
                                     "Expected format 'Family.Method'.")
                
                family, method = step.transform_ref.split(".", 1)
                
                # Get the handler (Factory/Instance) from registry
                # This returns the IPipelineOperation instance
                handler: IPipelineOperation = self.registry.get(family, build=False) 

                # 2. Resolve Inputs (Data Binding)
                # MVP Logic: 
                # - 0 inputs -> dataframe=None (Source)
                # - 1 input  -> dataframe=ParentData
                # - >1 inputs -> dataframe=First, others via kwargs (Convention needed here)
                
                primary_input = None
                extra_inputs = {}

                if step.input_bindings:
                    # Fetch primary parent
                    primary_parent_id = step.input_bindings[0]
                    primary_input = self.store.get_data(primary_parent_id)
                    
                    # Fetch secondary parents (if any)
                    # Convention: Passed as 'input_1', 'input_2' etc. in kwargs?
                    # Or specific names if defined in config?
                    # For MVP, we stick to primary flow. 
                    if len(step.input_bindings) > 1:
                        for i, pid in enumerate(step.input_bindings[1:], start=1):
                            extra_inputs[f"input_{i}"] = self.store.get_data(pid)

                # 3. Execute Logic
                # Merge static_config (params) with runtime inputs
                result_df = handler.execute(
                    dataframe=primary_input,
                    method=method,
                    params=step.static_config,
                    **extra_inputs
                )

                # 4. Store Result
                # We assume result is always the primary artifact for this step
                self.store.put(step_id, result_df)
                
            except Exception as e:
                logger.error(f"Execution failed at step '{step_id}': {str(e)}")
                # In Phase 2, we might wrap this in a detailed Error Artifact
                raise e

        logger.info("Execution completed successfully.")
        return self.store
