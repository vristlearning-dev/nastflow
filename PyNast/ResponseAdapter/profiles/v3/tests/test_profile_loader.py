"""
Unit Tests for Response Profile Loaders
"""
import json
import pytest
from typing import Dict, Any
from rich import print_json
from pydantic import ValidationError
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


from PyNast.ResponseAdapter.profiles.v3.loader import ResponseProfileLoader, FileResponseProfileLoader, PythonModuleResponseProfileLoader
from PyNast.ResponseAdapter.profiles.v3.exceptions import InvalidProfileFormatError, ProfileLoadError
from PyNast.ResponseAdapter.profiles.v3.profile_models import ResponseProfile
from PyNast.ResponseAdapter.profiles._test_profiles import DEFINED_PROFILES_RAW, USER_DASHBOARD_PROFILE_DICT


class TestResponseProfileLoader:
    """
    Tests for the ResponseProfileLoader (the new base class for dictionary-based loading).
    """

    @pytest.fixture
    def loader(self) -> ResponseProfileLoader:
        """Provides an instance of the loader."""
        return ResponseProfileLoader()

    def test_load_profile_success(self, loader: ResponseProfileLoader):
        """
        Tests that a valid raw profile dictionary is loaded successfully via load_profile.
        """
        # Arrange
        raw_profile = USER_DASHBOARD_PROFILE_DICT.copy()

        # Act
        profile = loader.load_profile(raw_profile)

        # Assert
        assert isinstance(profile, ResponseProfile)
        assert profile.profile_name == raw_profile["profile_name"]

    def test_load_profile_raises_validation_error(self, loader: ResponseProfileLoader):
        """
        Tests that an invalid raw profile dictionary raises InvalidProfileFormatError via load_profile.
        """
        # Arrange
        invalid_profile_dict = {"profile_name": "invalid_profile"} # Missing 'sections'

        # Act & Assert
        with pytest.raises(InvalidProfileFormatError) as exc_info:
            loader.load_profile(invalid_profile_dict)
        
        assert "Profile failed Pydantic validation" in str(exc_info.value)
        assert "sections" in str(exc_info.value) # Check that the error message mentions the missing field

    def test_load_all_profiles_success(self, loader: ResponseProfileLoader):
        """
        Tests that a dictionary of valid raw profiles is loaded successfully.
        """
        # Arrange
        raw_profiles_map = DEFINED_PROFILES_RAW.copy()

        # Act
        profiles = loader.load_all_profiles(raw_profiles_map)

        # Assert
        assert isinstance(profiles, dict)
        assert len(profiles) == len(raw_profiles_map)
        for name, profile in profiles.items():
            assert isinstance(profile, ResponseProfile)
            assert name in raw_profiles_map
            assert profile.profile_name == name

    def test_load_all_profiles_skips_invalid_entry_lenient_policy(self, loader: ResponseProfileLoader, caplog):
        """
        Tests that load_all_profiles skips invalid entries and continues with 'lenient' policy, logging a warning.
        """
        # Arrange
        invalid_profile_dict = {"profile_name": "invalid_profile"} # Missing 'sections'
        raw_profiles_map = {
            "valid_profile": USER_DASHBOARD_PROFILE_DICT,
            "invalid_profile_key": invalid_profile_dict,
        }

        # Act
        with caplog.at_level(logging.WARNING):
            profiles = loader.load_all_profiles(raw_profiles_map, policy='lenient')

        # Assert
        assert len(profiles) == 1
        assert "valid_profile" in profiles
        assert "invalid_profile_key" not in profiles

        # Assert that a warning was logged
        assert len(caplog.records) == 1
        assert caplog.records[0].levelname == "WARNING"
        assert "Skipping profile 'invalid_profile_key'" in caplog.text

    def test_load_all_profiles_raises_on_invalid_entry_strict_policy(self, loader: ResponseProfileLoader):
        """
        Tests that load_all_profiles raises an error on invalid entries with 'strict' policy.
        """
        # Arrange
        invalid_profile_dict = {"profile_name": "invalid_profile"} # Missing 'sections'
        raw_profiles_map = {
            "user_dashboard_profile": USER_DASHBOARD_PROFILE_DICT,
            "invalid_profile_key": invalid_profile_dict,
        }

        # Act & Assert
        with pytest.raises(InvalidProfileFormatError) as exc_info:
            loader.load_all_profiles(raw_profiles_map, policy='strict')
        
        # assert "Profile failed Pydantic validation" in str(exc_info.value)
        assert "invalid_profile_key" in str(exc_info.value)

    def test_load_all_profiles_handles_name_mismatch_lenient_policy(self, loader: ResponseProfileLoader, caplog):
        """
        Tests that a mismatch between the dictionary key and the internal profile_name is handled by logging a warning with 'lenient' policy.
        """
        # Arrange
        mismatched_profile = USER_DASHBOARD_PROFILE_DICT.copy()
        raw_profiles_map = {
            "a_different_key": mismatched_profile
        }

        # Act
        with caplog.at_level(logging.WARNING):
            profiles = loader.load_all_profiles(raw_profiles_map, policy='lenient')

        # Assert
        assert len(profiles) == 0 # The profile should be skipped

        # Assert that a warning was logged
        assert len(caplog.records) == 1
        assert caplog.records[0].levelname == "WARNING"
        assert "Skipping profile 'a_different_key'" in caplog.text
        assert "Profile name mismatch" in caplog.text

    def test_load_all_profiles_raises_on_name_mismatch_strict_policy(self, loader: ResponseProfileLoader):
        """
        Tests that a mismatch between the dictionary key and the internal profile_name raises an error with 'strict' policy.
        """
        # Arrange
        mismatched_profile = USER_DASHBOARD_PROFILE_DICT.copy()
        raw_profiles_map = {
            "a_different_key": mismatched_profile
        }

        # Act & Assert
        with pytest.raises(InvalidProfileFormatError) as exc_info:
            loader.load_all_profiles(raw_profiles_map, policy='strict')
        
        assert "Profile name mismatch" in str(exc_info.value)
        assert "a_different_key" in str(exc_info.value)
