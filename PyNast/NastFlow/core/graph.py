# In PyNast/NastFlow/core/graph.py
from typing import Dict, List, Set, Optional
from ..schemas.graph import StepNode

class PipelineGraph:
    """
    Validated Directed Acyclic Graph (DAG) representation of a pipeline.
    
    Responsibilities:
    1. Build DAG from StepNode.input_bindings.
    2. Validate (missing steps, self-dependencies, cycles).
    3. Expose adjacency structures for the planner.
    """

    def __init__(self, steps: Dict[str, StepNode]):
        """
        Initialize the PipelineGraph.

        Args:
            steps (Dict[str, StepNode]): A dictionary of StepNodes keyed by step_id.
        """
        self.nodes = steps
        self.edges_in: Dict[str, List[str]] = {}  # step_id -> list of parent step_ids
        self.edges_out: Dict[str, List[str]] = {} # step_id -> list of child step_ids
        
        self._build_graph()
        self._validate_acyclic()

    def _build_graph(self):
        """
        Translates declarative dependencies (input_bindings) into explicit edges.
        """
        # 1. Initialize adjacency lists for ALL nodes
        for step_id in self.nodes:
            self.edges_in[step_id] = []
            self.edges_out[step_id] = []

        # 2. Build edges
        for step_id, step in self.nodes.items():
            for dep_id in step.input_bindings:
                # Validation: Missing dependency
                if dep_id not in self.nodes:
                    raise ValueError(f"Step '{step_id}' depends on unknown step '{dep_id}'")
                
                # Validation: Self-dependency
                if dep_id == step_id:
                    raise ValueError(f"Step '{step_id}' cannot depend on itself.")

                # Record edges
                self.edges_in[step_id].append(dep_id)
                self.edges_out[dep_id].append(step_id)

    def _validate_acyclic(self):
        """
        Proves the graph is a DAG using DFS.
        Raises ValueError if a cycle is detected.
        """
        visited = set()
        recursion_stack = set()

        def dfs(node_id):
            visited.add(node_id)
            recursion_stack.add(node_id)

            for child_id in self.edges_out[node_id]:
                if child_id not in visited:
                    dfs(child_id)
                elif child_id in recursion_stack:
                    raise ValueError(f"Cycle detected in pipeline graph involving node '{child_id}'")

            recursion_stack.remove(node_id)

        for step_id in self.nodes:
            if step_id not in visited:
                dfs(step_id)