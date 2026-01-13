operations = [
    {
        "operation_family": "DataAggregate",
        "method": "groupby",
        "label": "Group data by 'driver' column",
        "parameters": {"by": "driver"}
    },
    {
        "operation_family": "DataAggregate",
        "method": "groupby",
        "label": "Group data by 'day' and 'branch', do not set as index",
        "parameters": {"by": ["day", "branch"], "as_index": False}
    },
    {
        "operation_family": "DataAggregate",
        "method": "groupby",
        "label": "Group data by 'operator', sort the groups",
        "parameters": {"by": "operator", "sort": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "agg",
        "label": "Calculate mean of 'bill' and sum/min of 'pizzas'",
        "parameters": {"func": {"bill": "mean", "pizzas": ["sum", "min"]}}
    },
    {
        "operation_family": "DataAggregate",
        "method": "agg",
        "label": "Calculate mean and median for all numeric columns",
        "parameters": {"func": ["mean", "median"]}
    },

    {
        "operation_family": "DataAggregate",
        "method": "agg",
        "label": "Calculate mean and median for all numeric columns",
        "parameters": {
            "func": ["mean", "median"],
            "numeric_only": True
        }
    },
    {
        "operation_family": "DataAggregate",
        "method": "agg",
        "label": "Calculate max of 'temperature' and mean of 'bill' across columns",
        "parameters": {"func": {"temperature": "max", "bill": "mean"}, "axis": 1}
    },
    {
        "operation_family": "DataAggregate",
        "method": "aggregate",
        "label": "Calculate count of 'driver' and unique count of 'branch'",
        "parameters": {"func": {"driver": "count", "branch": "nunique"}}
    },
    {
        "operation_family": "DataAggregate",
        "method": "aggregate",
        "label": "Apply a custom lambda function to 'bill' column",
        "parameters": {"func": {"bill": lambda x: x.max() - x.min()}}
    },
    {
        "operation_family": "DataAggregate",
        "method": "rolling",
        "label": "Create a rolling window object with window size 3",
        "parameters": {"window": 3}
    },
    {
        "operation_family": "DataAggregate",
        "method": "rolling",
        "label": "Create a 7-day rolling window with minimum 1 period",
        "parameters": {"window": "7D", "min_periods": 1}
    },
    {
        "operation_family": "DataAggregate",
        "method": "rolling",
        "label": "Create a centered rolling window of size 5 along columns",
        "parameters": {"window": 5, "center": True, "axis": 1}
    },
    {
        "operation_family": "DataAggregate",
        "method": "expanding",
        "label": "Create an expanding window object with min_periods 1",
        "parameters": {"min_periods": 1}
    },
    {
        "operation_family": "DataAggregate",
        "method": "expanding",
        "label": "Create an expanding window with min_periods 5 along columns",
        "parameters": {"min_periods": 5, "axis": 1}
    },
    {
        "operation_family": "DataAggregate",
        "method": "ewm",
        "label": "Create an EWM object with span 5",
        "parameters": {"span": 5}
    },
    {
        "operation_family": "DataAggregate",
        "method": "ewm",
        "label": "Create an EWM object with center of mass 0.5 and min_periods 0",
        "parameters": {"com": 0.5, "min_periods": 0}
    },
    {
        "operation_family": "DataAggregate",
        "method": "ewm",
        "label": "Create an EWM object with halflife 10, adjusting for NA",
        "parameters": {"halflife": 10, "adjust": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "corr",
        "label": "Calculate pairwise correlation for numeric columns",
        "parameters": {"numeric_only": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "corr",
        "label": "Calculate pairwise correlation, skipping NA values",
        "parameters": {"skipna": True, "numeric_only": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "cov",
        "label": "Calculate pairwise covariance for numeric columns",
        "parameters": {"numeric_only": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "skew",
        "label": "Calculate skewness of numeric columns",
        "parameters": {"numeric_only": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "skew",
        "label": "Calculate skewness along columns, skipping NA values",
        "parameters": {"axis": 1, "skipna": True, "numeric_only": True}
    },
    {
        "operation_family": "DataAggregate",
        "method": "kurtosis",
        "label": "Calculate kurtosis of numeric columns",
        "parameters": {"numeric_only": True}
    }
]

ASSIGN_LAMBDA_EXAMPLE = [
    {
        "operation_family": "DataTransform",
        "method": "assign",
        "label": "Create a new column 'pizza_area' using a lambda expression",
        "description": "This example demonstrates creating a new column 'pizza_area' by applying a lambda function as a string. The lambda calculates the area of a pizza given its diameter, assuming a 'diameter' column exists.",
        "parameters": {
            "pizza_area": "lambda df: df['diameter'] * 3.14159"
        }
    }
]

ASSIGN_EXAMPLES = ASSIGN_LAMBDA_EXAMPLE

EXAMPLES_MAP = {
    "assign_lambda": ASSIGN_EXAMPLES,
}

