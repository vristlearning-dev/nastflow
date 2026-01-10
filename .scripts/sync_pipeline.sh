#!/bin/bash

# This script syncs a single file from a source to a destination,
# creating the destination directory if it does not exist.
# It is a conversion of the sync_pipeline.ps1 script.

# Check for the correct number of arguments
if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <SourcePath> <DestPath>" >&2
    exit 1
fi

SourcePath="$1"
DestPath="$2"

# Check if the source file exists and is a file
if [ ! -f "$SourcePath" ]; then
    echo "Error: Source pipeline file not found at '$SourcePath'" >&2
    exit 1
fi

# Get the parent directory of the destination path
destDir=$(dirname "$DestPath")

# Create the destination directory if it doesn't exist
# The '-p' flag ensures parent directories are created as needed.
if [ ! -d "$destDir" ]; then
    mkdir -p "$destDir"
fi

# Copy the file, overwriting the destination if it exists.
# The '-f' flag forces the copy, similar to PowerShell's -Force.
cp -f "$SourcePath" "$DestPath"

echo "Successfully synced: $SourcePath -> $DestPath"
