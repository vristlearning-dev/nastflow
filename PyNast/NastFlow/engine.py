# PyNast/NastFlow/engine.py
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from .schemas.graph import PipelineSpec, StepNode
from .schemas.runtime import ExecutionPlan
from .core.graph import PipelineGraph
from .core.planner import PipelinePlanner
from .core.executor import PipelineExecutor
from .core.registry import TransformationRegistryManager
from .core.store import ArtifactStore

# Initialize module-level logger
logger = logging.getLogger("NastFlow.Engine")

class NastFlowEngine:
    """
    The High-Level Facade for the NastFlow Pipeline System.
    
    This class acts as the single entry point for:
    1. Compiling Pipeline Specifications into Executable Plans.
    2. Executing Plans with robust error handling and observability.
    3. Managing the lifecycle of the Registry and Execution Context.
    
    Usage:
        registry = TransformationRegistryManager()
        # ... register handlers ...
        engine = NastFlowEngine(registry)
        
        # One-shot execution
        results = engine.execute_pipeline(my_pipeline_spec)
        final_df = results.get_data("final_node_id")
    """

    def __init__(self, registry: TransformationRegistryManager):
        """
        Initialize the Engine with a configured Registry.

        Args:
            registry (TransformationRegistryManager): The source of truth for 
                                                      all operation handlers.
        """
        self._registry = registry
        self._planner = PipelinePlanner()
        self._execution_history: List[Dict[str, Any]] = [] # Simple in-memory audit log
        
        logger.info("NastFlowEngine initialized.")

    # =========================================================================
    # Public Business Logic (The Core API)
    # =========================================================================

    def compile(self, spec: PipelineSpec) -> ExecutionPlan:
        """
        Compiles a raw Pipeline Specification into a deterministic Execution Plan.

        Process:
        1. Validates the StepNodes and dependencies (via PipelineGraph).
        2. Performs Topological Sort to determine execution order.
        3. Returns the frozen 'Bytecode' (ExecutionPlan).

        Args:
            spec (PipelineSpec): The raw pipeline definition (from DB/UI).

        Returns:
            ExecutionPlan: The valid, ordered plan ready for execution.

        Raises:
            ValueError: If the pipeline contains cycles, missing deps, or invalid logic.
        """
        start_time = datetime.now()
        logger.info(f"Compiling pipeline '{spec.pipeline_id}' (Version {spec.version})...")

        try:
            # 1. Convert Spec List -> Dict[id, StepNode]
            # Assumes spec.steps are already StepNode objects. 
            # If they are PipelineStep (UI objects), a conversion layer is needed before this.
            # For this MVP, we assume the input is already normalized to StepNodes.
            
            # Map node_id -> StepNode
            step_map = {step.node_id: step for step in spec.steps}
            
            # 2. Build & Validate Graph
            graph = PipelineGraph(step_map)
            
            # 3. Generate Plan
            plan = self._planner.generate_plan(graph)
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"Compilation successful. Generated Plan ID: {plan.plan_id} ({len(plan.ordered_nodes)} steps) in {duration:.3f}s")
            
            return plan

        except Exception as e:
            logger.error(f"Compilation failed for pipeline '{spec.pipeline_id}': {str(e)}")
            raise

    def execute_plan(self, plan: ExecutionPlan, initial_context: Optional[Dict[str, Any]] = None) -> ArtifactStore:
        """
        Executes a pre-compiled Execution Plan.

        Args:
            plan (ExecutionPlan): The plan to execute.
            initial_context (dict, optional): Not used in MVP, but reserved for 
                                              global vars/config injection.

        Returns:
            ArtifactStore: The container holding all produced data artifacts.
        """
        start_time = datetime.now()
        run_id = f"run_{int(start_time.timestamp())}"
        
        logger.info(f"Starting execution run '{run_id}' for Plan '{plan.plan_id}'...")

        # Initialize Executor with our registry
        executor = PipelineExecutor(self._registry)
        
        try:
            # Run the executor
            store = executor.execute(plan)
            
            status = "SUCCESS"
            return store

        except Exception as e:
            status = "FAILED"
            logger.critical(f"Execution run '{run_id}' CRASHED: {str(e)}")
            raise
        
        finally:
            # Observability Hook: Record the run
            duration = (datetime.now() - start_time).total_seconds()
            self._record_history(run_id, plan.plan_id, status, duration)
            logger.info(f"Execution run '{run_id}' finished with status {status} in {duration:.3f}s")

    def execute_pipeline(self, spec: PipelineSpec) -> ArtifactStore:
        """
        Convenience method: Compiles AND Executes a pipeline in one go.
        
        Args:
            spec (PipelineSpec): The raw pipeline definition.
            
        Returns:
            ArtifactStore: All results.
        """
        plan = self.compile(spec)
        return self.execute_plan(plan)

    # =========================================================================
    # Observability & Debugging
    # =========================================================================

    def dump_artifacts(self, store: ArtifactStore, output_dir: str) -> None:
        """
        Dumps the contents of an ArtifactStore to disk for debugging.
        
        Args:
            store: The store to dump.
            output_dir: The directory to write files to.
        """
        logger.info(f"Dumping artifacts to '{output_dir}'...")
        try:
            store.dump_to_disk(output_dir)
            logger.info("Dump completed successfully.")
        except Exception as e:
            logger.error(f"Failed to dump artifacts: {str(e)}")
            raise

    def get_execution_history(self) -> List[Dict[str, Any]]:
        """
        Returns the list of recent execution runs.
        Useful for debugging or status dashboards.
        """
        return self._execution_history

    def inspect_registry(self) -> List[str]:
        """
        Returns a list of all registered operation families available to the engine.
        """
        # Assuming RegistryManagerF has list_all() or similar
        return self._registry.list_all()

    def _record_history(self, run_id: str, plan_id: str, status: str, duration: float):
        """Internal helper to log execution stats."""
        record = {
            "run_id": run_id,
            "plan_id": plan_id,
            "status": status,
            "duration_seconds": duration,
            "timestamp": datetime.now().isoformat()
        }
        self._execution_history.append(record)
        # Keep history bounded (e.g., last 100 runs)
        if len(self._execution_history) > 100:
            self._execution_history.pop(0)