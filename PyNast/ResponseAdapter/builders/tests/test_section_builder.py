# PyNast/ResponseAdapter/builders/tests/test_section_builder.py

import pytest
from unittest.mock import Mock, MagicMock

from PyNast.ResponseAdapter.builders.section_builder import SectionBuilder
from PyNast.ResponseAdapter.exc import exc as app_exc
from PyNast.ResponseAdapter.exc import exc_enum as enums
from PyNast.ResponseAdapter.profiles.v3 import profile_models as pm
from PyNast.ResponseAdapter.models.unions import AnyDisplaySection # Default validator

# --- Mocks and Fixtures ---

@pytest.fixture
def mock_registries(monkeypatch):
    """Mocks all registry `get` methods to succeed by default."""
    monkeypatch.setattr("PyNast.ResponseAdapter.registries.DataSourceResolverRegistry.get", MagicMock())
    monkeypatch.setattr("PyNast.ResponseAdapter.registries.ResponseIOTransformerRegistry.get", MagicMock())
    monkeypatch.setattr("PyNast.ResponseAdapter.registries.SimpleSchemaRegistry.get", MagicMock())

@pytest.fixture
def mock_build_strategy():
    """A mock for the injected ISectionBuildStrategy."""
    return Mock()

@pytest.fixture
def mock_adapter_input():
    """A mock for the injected IAdapterInput."""
    return Mock()

@pytest.fixture
def valid_data_provider_config():
    """A single, valid data provider configuration."""
    return pm.DataProviderConfig(
        data_source=pm.DataSourceConfig(source="response", path="self.payload"),
        resolver=pm.ResolverConfig(resolver_name="TestResolver"),
        schema_config=pm.SchemaConfig(schema_name="TestSchema", expects="dict", data_mapping="__root__")
    )

@pytest.fixture
def valid_section_config(valid_data_provider_config):
    """A complete, valid SectionConfig with one data provider."""
    return pm.SectionConfig(
        section_name="TestSection",
        view=pm.ViewConfig(view_type="test_view", field_mapping={"provider1": "data"}),
        data_providers={"provider1": valid_data_provider_config}
    )


class TestSectionBuilderV3:

    # NOTE: Passed
    def test_init_successfully(self, mock_adapter_input, mock_build_strategy):
        """Tests that the SectionBuilder can be initialized successfully."""
        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
        assert builder.adapter_input == mock_adapter_input
        assert builder.build_strategy == mock_build_strategy
        assert builder._section_config is None

    # NOTE: Passed
    def test_with_config_success(self, mock_adapter_input, mock_build_strategy, mock_registries, valid_section_config):
        """Tests that with_config succeeds with a valid configuration."""
        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
        builder.with_config(valid_section_config)
        assert builder._section_config == valid_section_config

    def test_with_config_raises_for_unregistered_resolver(self, mock_adapter_input, mock_build_strategy, monkeypatch, valid_section_config):
        mock_get = MagicMock(side_effect=app_exc.RegistryItemNotFoundError(message="Resolver not found", code=enums.RegistryCode.ITEM_NOT_FOUND))
        monkeypatch.setattr("PyNast.ResponseAdapter.registries.DataSourceResolverRegistry.get", mock_get)
        
        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
        
        with pytest.raises(app_exc.ProfileConfigError) as exc_info:
            builder.with_config(valid_section_config)
        
        assert exc_info.value.code_enum == enums.ProfileConfigCode.RESOLVER_CONFIG_INVALID

    def test_with_config_raises_for_unregistered_transformer(self, mock_adapter_input, mock_build_strategy, monkeypatch, valid_section_config):
            """Tests that with_config raises ProfileConfigError for an unregistered transformer."""
            # 1. Setup: Create a config with a bad transformer and mock the registry to fail
            valid_section_config.data_providers["provider1"].transformer_pipeline = [pm.TransformerConfig(transformer_name="Bad", consumes="dict", produces="dict")]
            
            mock_get = MagicMock(side_effect=app_exc.RegistryItemNotFoundError(message="Transformer not found", code=enums.RegistryCode.ITEM_NOT_FOUND))

            monkeypatch.setattr("PyNast.ResponseAdapter.registries.ResponseIOTransformerRegistry.get", mock_get)
    
            # 2. Mock out the other validation steps to isolate the test
            monkeypatch.setattr(SectionBuilder, "_validate_provider_resolvers", lambda *args, **kwargs: None)
            monkeypatch.setattr(SectionBuilder, "_validate_provider_schema", lambda *args, **kwargs: None)
    
            # 3. Act and Assert
            builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
            with pytest.raises(app_exc.ProfileConfigError) as exc_info:
                builder.with_config(valid_section_config)
    
            assert exc_info.value.code_enum == enums.ProfileConfigCode.TRANSFORMER_CONFIG_INVALID
            
    def test_with_config_raises_for_unregistered_schema(self, mock_adapter_input, mock_build_strategy, monkeypatch, valid_section_config):
        """Tests that with_config raises ProfileConfigError for an unregistered schema."""
        mock_get = MagicMock(side_effect=app_exc.RegistryItemNotFoundError(message="Schema not found", code=enums.RegistryCode.ITEM_NOT_FOUND))
        monkeypatch.setattr("PyNast.ResponseAdapter.registries.SimpleSchemaRegistry.get", mock_get)

        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)

        # 2. Mock out the other validation steps to isolate the test
        monkeypatch.setattr(SectionBuilder, "_validate_provider_resolvers", lambda *args, **kwargs: None)
        monkeypatch.setattr(SectionBuilder, "_validate_provider_transformers", lambda *args, **kwargs: None)


        with pytest.raises(app_exc.InvalidSchemaConfigError) as exc_info:
            builder.with_config(valid_section_config)

        assert exc_info.value.code_enum == enums.ProfileConfigCode.SCHEMA_CONFIG_INVALID

    def test_build_delegates_to_strategy_correctly(self, mock_adapter_input, mock_build_strategy, mock_registries, valid_section_config):
        """Tests that build() correctly calls the injected build strategy with the right arguments."""
        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
        builder.with_config(valid_section_config)

        # Call build with the dynamic validator
        builder.build(validator_union=AnyDisplaySection)

        # Assert that the strategy's build method was called once with the correct arguments
        mock_build_strategy.build_section.assert_called_once()
        args, kwargs = mock_build_strategy.build_section.call_args
        
        assert "config" in kwargs
        assert "context" in kwargs
        assert "validator_union" in kwargs
        assert kwargs["config"] == valid_section_config
        assert kwargs["context"] == mock_adapter_input
        assert kwargs["validator_union"] == AnyDisplaySection

    def test_build_raises_if_not_configured(self, mock_adapter_input, mock_build_strategy):
        """Tests that calling build() before with_config() raises an error."""
        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
        with pytest.raises(app_exc.SectionBuilderError) as exc_info:
            builder.build(validator_union=AnyDisplaySection)
        
        assert exc_info.value.code_enum == enums.SectionBuilderCode.INITIALIZATION_FAILURE

    def test_decorator_translates_fatal_error_on_build(self, mock_adapter_input, mock_build_strategy, valid_section_config, monkeypatch):
        """Tests that the @handle_builder_errors decorator translates a generic Exception."""
        # Configure the mock strategy to raise a non-V3 error
        mock_build_strategy.build_section.side_effect = AttributeError("Something went wrong")

        builder = SectionBuilder(mock_adapter_input, build_strategy=mock_build_strategy)
        monkeypatch.setattr(SectionBuilder, "_validate_section_config", lambda *args, **kwargs: None)
        builder.with_config(valid_section_config)
        

        with pytest.raises(app_exc.SectionBuilderError) as exc_info:
            builder.build(validator_union=AnyDisplaySection)
        
        # Assert that the decorator caught the AttributeError and translated it
        assert exc_info.value.code_enum == enums.SectionBuilderCode.GENERIC_BUILD_FAILURE
        assert "AttributeError" in exc_info.value.message