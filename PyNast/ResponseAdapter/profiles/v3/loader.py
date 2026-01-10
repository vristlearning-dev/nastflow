from __future__ import annotations
import json
import os
import importlib.util
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Literal, Optional, Union, List, overload

from pydantic import ValidationError

from .exceptions import ProfileLoadError, InvalidProfileFormatError
from .profile_models import ResponseProfile

# Attempt to import YAML, provide a helpful error if not installed
try:
    import yaml
except ImportError:
    yaml = None

logger = logging.getLogger(__name__)


# =============================================================================
# Interface Definition
# =============================================================================

class IResponseProfileLoader(ABC):
    """
    Defines the contract for loading ResponseProfile definitions from various sources.
    """

    @abstractmethod
    def load_profile(self, source_identifier: Any, **kwargs: Any) -> ResponseProfile:
        """Loads a single ResponseProfile from a specified source.

        This method is intended to load and validate a single profile definition.
        The nature of `source_identifier` and `kwargs` will depend on the
        concrete implementation (e.g., a dictionary, a file path, a database ID).

        Args:
            source_identifier (Any): An identifier for the profile source.
                                     Its type depends on the concrete loader.
            **kwargs (Any): Additional keyword arguments specific to the loader
                            implementation.

        Returns:
            ResponseProfile: The loaded and validated ResponseProfile object.

        Raises:
            ProfileLoadError: If the profile cannot be loaded from the source.
            InvalidProfileFormatError: If the loaded profile data is malformed
                                       or fails validation.
        """
        pass

    @abstractmethod
    def load_all_profiles(
        self,
        source: Any,
        policy: Literal['strict', 'lenient'] = 'strict',
        **kwargs: Any
    ) -> Dict[str, ResponseProfile]:
        """Loads multiple ResponseProfile definitions from a specified source.

        This method is designed to load and validate a collection of profile definitions.
        The `source` argument's type will vary based on the concrete implementation
        (e.g., a dictionary mapping profile names to definitions, a list of definitions,
        a directory path). The `policy` dictates error handling behavior.

        Args:
            source (Any): The source from which to load multiple profiles.
                          Its type depends on the concrete loader.
            policy (Literal['strict', 'lenient']): The error handling policy.
                                                   'strict' (default) raises an exception
                                                   on the first error. 'lenient' logs
                                                   errors and skips problematic profiles.
            **kwargs (Any): Additional keyword arguments specific to the loader
                            implementation.

        Returns:
            Dict[str, ResponseProfile]: A dictionary mapping profile names to their
                                        loaded and validated ResponseProfile objects.

        Raises:
            ProfileLoadError: If the profiles cannot be loaded from the source.
            InvalidProfileFormatError: If any loaded profile data is malformed
                                       or fails validation (in 'strict' mode).
        """
        pass


# =============================================================================
# Private Helper Functions for Raw Data Loading
# =============================================================================

def _load_raw_dict_from_file(file_path: str) -> Dict[str, Any]:
    """
    Loads a raw dictionary from a single JSON or YAML file.
    """
    if not os.path.exists(file_path):
        raise ProfileLoadError(file_path, f"File not found: {file_path}")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.endswith(('.json', '.rprofile.json')):
                return json.load(f)
            elif file_path.endswith(('.yaml', '.yml', '.rprofile.yaml', '.rprofile.yml')):
                if yaml is None:
                    raise ProfileLoadError(
                        file_path,
                        "PyYAML is not installed. Please install it to load YAML profiles (pip install PyYAML)."
                    )
                return yaml.safe_load(f)
            else:
                raise ProfileLoadError(
                    file_path,
                    "Unsupported file extension."
                )
    except (IOError, OSError) as e:
        raise ProfileLoadError(file_path, f"Error reading file: {e}")
    except (json.JSONDecodeError, yaml.YAMLError) as e:
        raise InvalidProfileFormatError(file_path, f"Invalid file content (JSON/YAML parsing error): {e}")

def _load_raw_map_from_module(module_path: str, object_name: str) -> Dict[str, Any]:
    """
    Loads a dictionary of raw profiles from a specified object in a Python module.
    """
    try:
        module = importlib.import_module(module_path)
    except ImportError as e:
        raise ProfileLoadError(module_path, f"Could not import module '{module_path}': {e}")
    except Exception as e:
        raise ProfileLoadError(module_path, f"An unexpected error occurred while importing module '{module_path}': {e}")

    if not hasattr(module, object_name):
        raise ProfileLoadError(module_path, f"Object '{object_name}' not found in module {module_path}")
    
    profiles_map = getattr(module, object_name)
    
    if not isinstance(profiles_map, dict):
        raise ProfileLoadError(module_path, f"Object '{object_name}' in module '{module_path}' is not a dictionary.")
    
    return profiles_map

def _process_single_file(
    file_path: str, 
    policy: str
) -> Optional[Dict[str, Any]]:
    """
    Helper to read and parse a single file, applying a policy for I/O errors.

    This function's only responsibility is to load raw data from a file.
    It does NOT validate the content against the ResponseProfile model.

    Args:
        file_path (str): The path to the file to load.
        policy (str): 'strict' or 'lenient'. Determines error handling for
                      file-not-found or parsing errors.

    Returns:
        Optional[Dict[str, Any]]: The raw, parsed content of the file as a
                                  dictionary, or None if the policy is 'lenient'
                                  and an error occurs.
    """
    try:
        # Step 1: Attempt to load the raw dictionary from the file.
        # This helper handles file existence, read permissions, and basic
        # JSON/YAML parsing.
        return _load_raw_dict_from_file(file_path)

    except (ProfileLoadError, InvalidProfileFormatError) as e:
        # Step 2: Handle errors based on the policy.
        # If in 'strict' mode, let the exception propagate up.
        if policy == 'strict':
            raise
        # If in 'lenient' mode, log the error and return None, allowing
        # the calling process to continue with other files.
        logger.warning(f"Skipping file {file_path} due to read/parse error: {e}")
        return None


# =============================================================================
# Main ResponseProfileLoader Class
# =============================================================================

class ResponseProfileLoader(IResponseProfileLoader):
    """
    Loads, validates, and manages ResponseProfile definitions from various sources
    using a central validation and policy engine.
    """

    def _load_profile_from_dict(self, raw_profile_dict: Dict[str, Any]) -> ResponseProfile:
        """
        Template method to validate a raw dictionary against the ResponseProfile model.
        """
        try:
            return ResponseProfile.model_validate(raw_profile_dict)
        except ValidationError as e:
            profile_name = raw_profile_dict.get("profile_name", "unknown")
            raise InvalidProfileFormatError(profile_name, f"Profile failed Pydantic validation: {e}")

    def _load_with_policy(
        self,
        profile_name: str,
        raw_profile_dict: Dict[str, Any],
        policy: Literal['strict', 'lenient']
    ) -> Optional[ResponseProfile]:
        """
        Private helper to load a single profile from a dict and handle policies.
        """
        try:
            internal_profile_name = raw_profile_dict.get('profile_name')
            if internal_profile_name != profile_name:
                raise InvalidProfileFormatError(
                    profile_name,
                    f"Profile name mismatch: map key '{profile_name}' does not match profile_name "
                    f"'{internal_profile_name}' inside the dictionary."
                )
            
            return self._load_profile_from_dict(raw_profile_dict)
            
        except (InvalidProfileFormatError, ProfileLoadError, ValidationError) as e:
            if policy == 'strict':
                raise
            logger.warning(f"Skipping profile '{profile_name}' due to error: {e}")
            return None

    def load_profile(self, source_identifier: Any, **kwargs: Any) -> ResponseProfile:
        """Loads a single ResponseProfile from a raw dictionary.

        This concrete implementation expects `source_identifier` to be a dictionary
        containing the raw data for a single profile. It validates this dictionary
        against the `ResponseProfile` Pydantic model.

        Args:
            source_identifier (Any): A dictionary representing the raw data for a
                                     single ResponseProfile.
            **kwargs (Any): Additional keyword arguments (currently not used but
                            kept for interface compatibility).

        Returns:
            ResponseProfile: The loaded and validated ResponseProfile object.

        Raises:
            InvalidProfileFormatError: If `source_identifier` is not a dictionary
                                       or if the profile data fails Pydantic validation.
        """
        if not isinstance(source_identifier, dict):
            raise InvalidProfileFormatError("dict_loader", "Input must be a dictionary.")
        return self._load_profile_from_dict(source_identifier)

    def load_all_profiles(
        self,
        source: Union[Dict[str, Dict[str, Any]], List[Dict[str, Any]]],
        policy: Literal['strict', 'lenient'] = 'strict',
        **kwargs: Any
    ) -> Dict[str, ResponseProfile]:
        """Loads multiple ResponseProfiles from a dictionary map or a list of raw profile dictionaries.

        This method processes a collection of raw profile data, which can be either
        a dictionary where keys are profile names and values are raw profile dictionaries,
        or a list of raw profile dictionaries. Each profile is validated against the
        `ResponseProfile` Pydantic model.

        Args:
            source (Union[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]):
                The raw source data containing one or more profile definitions.
                Can be a dictionary mapping profile names to their raw data,
                or a list of raw profile dictionaries.
            policy (Literal['strict', 'lenient']): The error handling policy.
                                                   'strict' (default) raises an exception
                                                   on the first error. 'lenient' logs
                                                   errors and skips problematic profiles.
            **kwargs (Any): Additional keyword arguments (currently not used but
                            kept for interface compatibility).

        Returns:
            Dict[str, ResponseProfile]: A dictionary mapping profile names to their
                                        loaded and validated ResponseProfile objects.

        Raises:
            ProfileLoadError: If the `source` is of an unsupported type.
            InvalidProfileFormatError: If any profile data is malformed or fails
                                       Pydantic validation (in 'strict' mode).
        """
        profiles: Dict[str, ResponseProfile] = {}
        
        if isinstance(source, dict):
            for profile_name, raw_profile_dict in source.items():
                profile = self._load_with_policy(profile_name, raw_profile_dict, policy)
                if profile:
                    profiles[profile_name] = profile
        elif isinstance(source, list):
            for raw_profile_dict in source:
                profile_name = raw_profile_dict.get('profile_name')
                if not profile_name:
                    if policy == 'strict':
                        raise InvalidProfileFormatError("unknown", "Profile in list is missing 'profile_name'.")
                    logger.warning("Skipping profile in list because it is missing 'profile_name'.")
                    continue
                
                profile = self._load_with_policy(profile_name, raw_profile_dict, policy)
                if profile:
                    profiles[profile_name] = profile
        else:
            raise ProfileLoadError(str(source), "Unsupported source type for load_all_profiles. Must be a dict or a list.")
            
        return profiles

    @overload
    @classmethod
    def from_files(
        cls,
        source: Union[str, List[str]],
        policy: Literal['strict', 'lenient'] = 'strict',
        *,
        build: Literal[True] = True
    ) -> Dict[str, ResponseProfile]:
        ...

    @overload
    @classmethod
    def from_files(
        cls,
        source: Union[str, List[str]],
        policy: Literal['strict', 'lenient'] = 'strict',
        *,
        build: Literal[False]
    ) -> Dict[str, Dict[str, Any]]:
        ...

    @classmethod
    def from_files(
        cls,
        source: Union[str, List[str]],
        policy: Literal['strict', 'lenient'] = 'strict',
        *,
        build: bool = True
    ) -> Union[Dict[str, ResponseProfile], Dict[str, Dict[str, Any]]]:
        """Factory method to load multiple ResponseProfiles from file system sources.

        This method supports loading profiles from:
        - A single file path.
        - A list of file paths.
        - A directory, from which it will discover all files ending with
          '.json', '.yaml', '.yml', '.rprofile.json', '.rprofile.yaml', or '.rprofile.yml'.

        Each file is expected to contain either a single profile definition,
        a dictionary mapping profile names to profile definitions, or a list
        of profile definitions.

        Args:
            source (Union[str, List[str]]): The file path, directory path, or
                                            list of file paths to load profiles from.
            policy (Literal['strict', 'lenient']): The error handling policy.
                                                   'strict' (default) raises an exception
                                                   on the first error. 'lenient' logs
                                                   errors and skips problematic profiles.
            build (bool): If True (default), returns fully validated `ResponseProfile`
                          objects. If False, returns the raw, unvalidated dictionaries,
                          allowing for "lazy" loading.

        Returns:
            Union[Dict[str, ResponseProfile], Dict[str, Dict[str, Any]]]:
                If `build` is True, a dictionary mapping profile names to their
                loaded and validated ResponseProfile objects.
                If `build` is False, a dictionary mapping profile names to their
                raw, unvalidated profile dictionaries.

        Raises:
            ProfileLoadError: If the source is invalid (e.g., not found, unsupported type)
                              or if a file cannot be read/parsed (in 'strict' mode).
            InvalidProfileFormatError: If any loaded profile data is malformed or fails
                                       Pydantic validation (in 'strict' mode, when `build` is True).
        """
        # Stage 1: Discover all file paths to be processed.
        paths_to_process = []

        # if the source is a list of files
        if isinstance(source, list):
            paths_to_process = source
        
        # if the source is a directory that may contain multiple profile files
        elif os.path.isdir(source):
            paths_to_process = [
                os.path.join(source, fn) for fn in os.listdir(source)
                if fn.endswith(('.rprofile.json', '.rprofile.yaml', '.rprofile.yml'))
            ]
        elif os.path.isfile(source):
            paths_to_process.append(source)
        else:
            raise ProfileLoadError(str(source), f"Source is not a valid file, directory, or list of files: {source}")

        # Stage 2: Aggregate raw profile data from all discovered files.
        all_raw_profiles: Dict[str, Dict[str, Any]] = {}
        for file_path in paths_to_process:
            # The _process_single_file helper now only reads and parses the file.
            raw_data = _process_single_file(file_path, policy)
            if not raw_data:
                continue

            # The content of a file can be a single profile dict, a list of them,
            # or a map of them. We need to handle all cases.
            if isinstance(raw_data, list):
                # If the file contains a list of profiles
                for item in raw_data:
                    profile_name = item.get('profile_name')
                    if profile_name and isinstance(item, dict):
                        if profile_name in all_raw_profiles:
                            logger.warning(f"Duplicate profile name '{profile_name}' found in {file_path}. Overwriting.")
                        all_raw_profiles[profile_name] = item
                    elif policy == 'strict':
                        raise InvalidProfileFormatError(file_path, f"Item in list from {file_path} is not a valid profile dictionary or is missing 'profile_name'.")
                    else:
                        logger.warning(f"Skipping item in list from {file_path} because it is not a valid profile dictionary or is missing 'profile_name'.")

            elif isinstance(raw_data, dict):
                # If the file contains a single profile or a map of profiles
                if 'profile_name' in raw_data:
                    # Case 1: A single profile dictionary
                    profile_name = raw_data['profile_name']
                    if profile_name in all_raw_profiles:
                        logger.warning(f"Duplicate profile name '{profile_name}' found in {file_path}. Overwriting.")
                    all_raw_profiles[profile_name] = raw_data
                else:
                    # Case 2: A map of profile_name -> profile_dict
                    for profile_name, profile_dict in raw_data.items():
                        if isinstance(profile_dict, dict):
                            if profile_name in all_raw_profiles:
                                logger.warning(f"Duplicate profile name '{profile_name}' found in {file_path}. Overwriting.")
                            all_raw_profiles[profile_name] = profile_dict
                        elif policy == 'strict':
                            raise InvalidProfileFormatError(file_path, f"Value for key '{profile_name}' in {file_path} is not a valid profile dictionary.")
                        else:
                            logger.warning(f"Skipping key '{profile_name}' in {file_path} because its value is not a dictionary.")
            else:
                if policy == 'strict':
                    raise InvalidProfileFormatError(file_path, f"File content of {file_path} is not a valid format (expected a dictionary or a list).")
                else:
                    logger.warning(f"Skipping file {file_path} because its content is not a dictionary or a list.")

        # Stage 3: Conditionally build (validate) the profiles.
        # This is the final step that separates raw loading from validation.
        if not build:
            # If build is False, we return the raw, non-validated dictionaries.
            # This enables "lazy loading" for consumers who need it.
            return all_raw_profiles
        else:
            # If build is True (default), we proceed to the validation stage.
            # We create a new loader instance to call the instance method.
            loader_instance = cls()
            return loader_instance.load_all_profiles(all_raw_profiles, policy=policy)

    @classmethod
    def from_module(
        cls,
        module_string: str,
        policy: Literal['strict', 'lenient'] = 'strict',
        object_name: str = "DEFINED_PROFILES_RAW"
    ) -> Dict[str, ResponseProfile]:
        """Factory classmethod to load multiple ResponseProfiles from a Python module.

        This method loads a dictionary of raw profile definitions from a specified
        object within a Python module. It then delegates to `load_all_profiles`
        to validate and process these definitions.

        Args:
            module_string (str): The dot-notated path to the module (e.g., 'profiles._test_profiles').
            policy (Literal['strict', 'lenient']): The error handling policy.
                                                   'strict' (default) raises an exception
                                                   on the first error. 'lenient' logs
                                                   errors and skips problematic profiles.
            object_name (str): The name of the dictionary object within the module
                               to load (default is "DEFINED_PROFILES_RAW").

        Returns:
            Dict[str, ResponseProfile]: A dictionary mapping profile names to their
                                        loaded and validated ResponseProfile objects.

        Raises:
            ProfileLoadError: If the module cannot be imported, the object is not found,
                              or the object is not a dictionary.
            InvalidProfileFormatError: If any loaded profile data is malformed or fails
                                       Pydantic validation (in 'strict' mode).
        """
        profiles_map = _load_raw_map_from_module(module_string, object_name)
        
        loader_instance = cls()
        return loader_instance.load_all_profiles(profiles_map, policy=policy)
