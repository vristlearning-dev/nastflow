"""
Unit Tests for Response Profile Loaders
"""
from rich import print as pprint
import pytest
import logging
import json, os
from typing import Dict, Any, List

from pydantic import ValidationError

from PyNast.ResponseAdapter.profiles.v3.loader import ResponseProfileLoader
from PyNast.ResponseAdapter.profiles.v3.exceptions import InvalidProfileFormatError, ProfileLoadError
from PyNast.ResponseAdapter.profiles.v3.profile_models import ResponseProfile
from PyNast.ResponseAdapter.profiles._test_profiles import DEFINED_PROFILES_RAW, USER_DASHBOARD_PROFILE_DICT

try:
    import yaml
except ImportError:
    yaml = None

class TestResponseProfileLoader:
    """
    Tests for the ResponseProfileLoader's core instance methods (loading from dicts and lists).
    """

    @pytest.fixture
    def loader(self) -> ResponseProfileLoader:
        """Provides an instance of the loader."""
        return ResponseProfileLoader()

    def test_load_profile_success(self, loader: ResponseProfileLoader):
        """Tests that a valid raw profile dictionary is loaded successfully."""
        profile = loader.load_profile(USER_DASHBOARD_PROFILE_DICT.copy())
        assert isinstance(profile, ResponseProfile)
        assert profile.profile_name == USER_DASHBOARD_PROFILE_DICT["profile_name"]

    def test_load_profile_raises_validation_error(self, loader: ResponseProfileLoader):
        """Tests that an invalid raw profile dictionary raises an error."""
        with pytest.raises(InvalidProfileFormatError):
            loader.load_profile({"profile_name": "invalid"})

    # --- Dictionary-based load_all_profiles tests ---
    def test_load_all_from_dict_success(self, loader: ResponseProfileLoader):
        profiles = loader.load_all_profiles(DEFINED_PROFILES_RAW.copy())
        assert len(profiles) == len(DEFINED_PROFILES_RAW)

    def test_load_all_from_dict_raises_strict(self, loader: ResponseProfileLoader):
        """Tests that load_all_profiles (from dict) raises an error with 'strict' policy."""
        invalid_map = {"invalid_key": {"profile_name": "invalid"}}
        with pytest.raises(InvalidProfileFormatError):
            loader.load_all_profiles(invalid_map, policy='strict')

    # --- List-based load_all_profiles tests ---
    def test_load_all_from_list_success(self, loader: ResponseProfileLoader):
        """Tests that a list of valid raw profiles is loaded successfully."""
        raw_list = list(DEFINED_PROFILES_RAW.values())
        profiles = loader.load_all_profiles(raw_list)
        assert len(profiles) == len(raw_list)

    def test_load_all_from_list_skips_invalid_lenient(self, loader: ResponseProfileLoader, caplog):
        """Tests that load_all_profiles (from list) skips invalid entries with 'lenient' policy."""
        raw_list = [USER_DASHBOARD_PROFILE_DICT, {"profile_name": "invalid"}]
        with caplog.at_level(logging.WARNING):
            profiles = loader.load_all_profiles(raw_list, policy='lenient')
        assert len(profiles) == 1
        assert "Skipping profile 'invalid'" in caplog.text

    def test_load_all_from_list_raises_strict(self, loader: ResponseProfileLoader):
        """Tests that load_all_profiles (from list) raises an error with 'strict' policy."""
        raw_list = [USER_DASHBOARD_PROFILE_DICT, {"profile_name": "invalid"}]
        with pytest.raises(InvalidProfileFormatError):
            loader.load_all_profiles(raw_list, policy='strict')


class TestFactoryFromFiles:
    """Tests for the `ResponseProfileLoader.from_files` classmethod factory."""

    @pytest.fixture
    def test_profiles_path(self) -> str:
        """Returns the path to the static test profiles directory."""
        # Assumes tests are run from the project root
        return "PyNast/ResponseAdapter/profiles/v3/_test_profiles"

    @pytest.fixture
    def single_json_profile_path(self, test_profiles_path: str) -> str:
        """Returns the path to a single valid JSON profile file."""
        return os.path.join(test_profiles_path, "user_dashboard.rprofile.json")

    @pytest.fixture
    def single_yaml_profile_path(self, test_profiles_path: str) -> str:
        """Returns the path to a single valid YAML profile file."""
        return os.path.join(test_profiles_path, "simple_user.rprofile.yaml")

    def test_from_files_loads_directory_lenient(self, test_profiles_path: str, caplog):
        """
        Tests loading from a directory with lenient policy.
        It should load the 4 valid single-profile files and skip the 4 invalid/unsupported ones.
        """
        with caplog.at_level(logging.WARNING):
            profiles = ResponseProfileLoader.from_files(test_profiles_path, policy='lenient')
        
        # Should load the 4 valid single-profile files
        assert len(profiles) == 4
        assert "user_dashboard_profile" in profiles
        assert "product_page_profile" in profiles
        assert "simple_user_profile" in profiles
        assert "project_dashboard_v3" in profiles
        
        # Should log warnings for the 4 files it skips
        assert len(caplog.records) == 4
        assert "Skipping profile from" in caplog.text
        assert "invalid_syntax.rprofile.json" in caplog.text
        assert "invalid_schema.rprofile.json" in caplog.text
        assert "all_profiles.rprofile.json" in caplog.text # Fails validation (dict of dicts)
        assert "all_profiles.rprofile.yaml" in caplog.text # Fails validation (dict of dicts)

    def test_from_files_loads_directory_strict(self, test_profiles_path: str):
        """Tests that loading from a directory with strict policy raises an error on the first invalid file."""
        with pytest.raises(InvalidProfileFormatError):
            ResponseProfileLoader.from_files(test_profiles_path, policy='strict')

    def test_from_files_loads_single_json_file(self, single_json_profile_path: str):
        """Tests loading from a single valid JSON file path."""
        profiles = ResponseProfileLoader.from_files(single_json_profile_path)
        assert len(profiles) == 1
        assert "user_dashboard_profile" in profiles

    def test_from_files_loads_single_yaml_file(self, single_yaml_profile_path: str):
        """Tests loading from a single valid YAML file path."""
        profiles = ResponseProfileLoader.from_files(single_yaml_profile_path)
        assert len(profiles) == 1
        assert "simple_user_profile" in profiles

    def test_from_files_loads_list_of_files(self, single_json_profile_path: str, single_yaml_profile_path: str, caplog):
        """Tests loading from a list of file paths, including a non-existent one."""
        file_list = [
            single_json_profile_path,
            single_yaml_profile_path,
            "/non/existent/file.json"
        ]
        with caplog.at_level(logging.WARNING):
            profiles = ResponseProfileLoader.from_files(file_list, policy='lenient')
        
        assert len(profiles) == 2
        assert "user_dashboard_profile" in profiles
        assert "simple_user_profile" in profiles
        assert "Skipping profile from" in caplog.text
        assert "non/existent/file.json" in caplog.text

    def test_from_files_raises_on_invalid_path(self):
        """Tests that an error is raised if the path is not a file, dir, or list."""
        with pytest.raises(ProfileLoadError):
            ResponseProfileLoader.from_files("/non/existent/path")


class TestFactoryFromModule:
    """Tests for the `ResponseProfileLoader.from_module` classmethod factory."""

    @pytest.fixture
    def profiles_module_string(self) -> str:
        """Returns the dot-notated path to the test profiles python module."""
        return "PyNast.ResponseAdapter.profiles._test_profiles"

    def test_from_module_success(self, profiles_module_string: str):
        """Tests loading profiles from a valid Python module."""
        profiles = ResponseProfileLoader.from_module(profiles_module_string)
        assert len(profiles) == len(DEFINED_PROFILES_RAW)
        assert "user_dashboard_profile" in profiles
        pprint(DEFINED_PROFILES_RAW)

    def test_from_module_raises_on_module_not_found(self):
        """Tests that an error is raised if the module string is incorrect."""
        with pytest.raises(ProfileLoadError):
            ResponseProfileLoader.from_module("non.existent.module")

    def test_from_module_raises_on_object_not_found(self, profiles_module_string: str):
        """Tests that an error is raised if the object_name is not in the module."""
        with pytest.raises(ProfileLoadError):
            ResponseProfileLoader.from_module(profiles_module_string, object_name="NON_EXISTENT_OBJECT")
