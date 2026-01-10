import pandas as pd
import sys
import json
import os
import io

def get_file_extension(filepath):
    return os.path.splitext(filepath)[1].lower()

def load_sample(filepath, nrows=1000):
    ext = get_file_extension(filepath)
    try:
        if ext == '.csv':
            return pd.read_csv(filepath, nrows=nrows)
        elif ext in ['.xls', '.xlsx']:
            return pd.read_excel(filepath, nrows=nrows)
        elif ext == '.json':
            # JSON might not support nrows directly depending on orientation, 
            # but we try reading standard format
            return pd.read_json(filepath)
        elif ext == '.parquet':
            # Parquet engine often supports reading specific row groups or limit, 
            # but standard pandas read_parquet reads full file. 
            # We'll read it and slice it for simplicity in this context script.
            df = pd.read_parquet(filepath)
            return df.head(nrows)
        elif ext == '.pkl' or ext == '.pickle':
            df = pd.read_pickle(filepath)
            return df.head(nrows)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")
    except Exception as e:
        return None, str(e)

def analyze_dataframe(df):
    """
    Generates a rich context dictionary from the DataFrame.
    """
    if df is None:
        return None
    
    # 1. Basic Info
    buffer = io.StringIO()
    df.info(buf=buffer)
    info_str = buffer.getvalue()
    
    # 2. Dtypes mapping
    dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}
    
    # 3. Statistics (Describe)
    # include='all' handles numeric and categorical
    desc = df.describe(include='all').to_dict()
    
    # 4. Null Analysis
    null_counts = df.isnull().sum().to_dict()
    total_rows = len(df)
    
    columns_analysis = {}
    for col in df.columns:
        columns_analysis[col] = {
            "dtype": dtypes[col],
            "null_count": null_counts[col],
            "null_percentage": (null_counts[col] / total_rows) * 100,
            "sample_values": df[col].dropna().head(5).tolist(),
            "stats": desc.get(col, {})
        }

    return {
        "rows_analyzed": len(df),
        "total_columns": len(df.columns),
        "columns": list(df.columns),
        "column_details": columns_analysis,
        "raw_info": info_str
    }

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No file path provided"}))
        sys.exit(1)
        
    filepath = sys.argv[1]
    
    if not os.path.exists(filepath):
        print(json.dumps({"error": f"File not found: {filepath}"}))
        sys.exit(1)
        
    df = load_sample(filepath)
    
    if isinstance(df, tuple): # Error tuple
        print(json.dumps({"error": f"Failed to load file: {df[1]}"}))
        sys.exit(1)
        
    analysis = analyze_dataframe(df)
    print(json.dumps(analysis, indent=2, default=str)) # default=str handles datetime serialization

if __name__ == "__main__":
    main()
