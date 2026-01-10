# In PyNast/NastFlow/core/interfaces.py
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List
import pandas as pd
from ..schemas.pipeline_step import PipelineStep

class IPipelineOperation(ABC):
    """
    Interface for a handler that executes a family of related pipeline operations.
    
    Each implementation (e.g., DataTransformHandler, DataIOHandler) is responsible
    for a specific 'operation_family'. It encapsulates the logic to dispatch
    specific 'methods' (e.g., 'filter', 'read_csv') within that family.
    """
    
    @abstractmethod
    def execute(self, 
                dataframe: Optional[pd.DataFrame], 
                method: str, 
                params: Dict[str, Any],
                **kwargs: Any
               ) -> Optional[pd.DataFrame]:
        """
        Executes a specific method within the operation family.

        Args:
            dataframe (Optional[pd.DataFrame]): The primary input data. 
                                                May be None for 'read' operations.
            method (str): The specific method to execute (e.g., "rename", "read_csv").
            params (Dict[str, Any]): A dictionary of parameters for that method.
            **kwargs: Additional contextual data, e.g., 'right_df' for merge operations.

        Returns:
            Optional[pd.DataFrame]: The transformed DataFrame, or None for 'to' operations.
        """
        pass

class IPipelineExecutor(ABC):
    """
    Interface for the main pipeline execution engine.
    
    The executor is responsible for orchestrating the flow of data through
    a sequence of steps. It interacts with the TransformationRegistry to
    find the correct IPipelineOperation for each step.
    """
    
    @abstractmethod
    def execute(self, start_index: int = 0) -> pd.DataFrame:
        """
        Executes the pipeline from a given start index.

        Args:
            start_index (int): The zero-based index of the step to start execution from.
                               Defaults to 0 (the beginning).

        Returns:
            pd.DataFrame: The final transformed DataFrame after all steps are executed.
        """
        pass
