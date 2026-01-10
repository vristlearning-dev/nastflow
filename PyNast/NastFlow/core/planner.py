# In PyNast/NastFlow/core/planner.py
from typing import List, Dict
from collections import deque
from ..schemas.runtime import ExecutionPlan
from ..schemas.graph import StepNode, PipelineSpec
from ..schemas.pipeline_step import PipelineStep
from .graph import PipelineGraph

class PipelinePlanner:
    """
    Responsibilities:
    1. Take a validated PipelineGraph.
    2. Flatten it into a deterministic linear sequence (Topological Sort).
    3. Produce the ExecutionPlan DTO.
    """

    def generate_plan(self, graph: PipelineGraph) -> ExecutionPlan:
        """
        Generates a linear ExecutionPlan from the graph using Kahn's Algorithm.
        
        Args:
            graph (PipelineGraph): A validated DAG.
            
        Returns:
            ExecutionPlan: Containing the ordered list of StepNodes.
        """
        # 1. Calculate initial in-degrees based on the graph structure
        in_degree: Dict[str, int] = {
            step_id: len(parents) 
            for step_id, parents in graph.edges_in.items()
        }
        
        # 2. Initialize Queue with all root nodes (0 in-degree)
        queue = deque([
            step_id for step_id, degree in in_degree.items() if degree == 0
        ])
        
        # Ensure deterministic order for nodes with same priority (optional but good for testing)
        # Deque doesn't support sorting, so we just sort the initial list if needed.
        # For strict determinism, we might prioritize by step_id, but queue logic dominates.
        
        ordered_step_ids: List[str] = []

        # 3. Process the Queue (Kahn's Algorithm)
        while queue:
            # Pop current node
            current_id = queue.popleft()
            ordered_step_ids.append(current_id)
            
            # Iterate neighbors
            for neighbor_id in graph.edges_out[current_id]:
                in_degree[neighbor_id] -= 1
                if in_degree[neighbor_id] == 0:
                    queue.append(neighbor_id)

        # 4. Final Validation (Sanity Check)
        if len(ordered_step_ids) != len(graph.nodes):
            raise ValueError("Planner failed to sort all nodes. Graph might contain cycles or detached nodes.")

        # 5. Construct the Result
        ordered_nodes = [graph.nodes[step_id] for step_id in ordered_step_ids]
        
        return ExecutionPlan(
            ordered_nodes=ordered_nodes
        )


class PipelineSpecPlanner:
    """
    Responsibilities:
    1. Bridge the gap between Design Time (PipelineStep) and Compilation (PipelineSpec).
    2. Convert user-friendly 'PipelineStep' objects into executable 'StepNode' IR.
    3. Infer dependencies (Input Bindings) based on the list order (Linear Chain).
    """

    def generate_spec(self, 
                      steps: List[PipelineStep], 
                      pipeline_id: str, 
                      version: int = 1) -> PipelineSpec:
        """
        Converts a linear list of PipelineSteps into a connected PipelineSpec.
        
        Args:
            steps: Ordered list of design-time steps.
            pipeline_id: The ID of the pipeline.
            version: Version number.
            
        Returns:
            PipelineSpec: Containing the linked StepNodes.
        """
        step_nodes: List[StepNode] = []
        previous_step_id = None

        for step in steps:
            # 1. Resolve Bindings (Linear Strategy)
            input_bindings = []
            if previous_step_id:
                input_bindings.append(previous_step_id)

            # 2. Construct Transform Reference
            # Format: "Family.Method" (e.g. "DataTransform.filter")
            transform_ref = f"{step.operation_family}.{step.method}"

            # 3. Create Node
            node = StepNode(
                node_id=step.step_id,
                transform_ref=transform_ref,
                input_bindings=input_bindings,
                static_config=step.parameters
            )
            step_nodes.append(node)

            # Update pointer for next iteration
            previous_step_id = step.step_id

        return PipelineSpec(
            pipeline_id=pipeline_id,
            steps=step_nodes,
            version=version
        )