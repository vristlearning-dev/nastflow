
import unittest
from unittest.mock import Mock

# Assuming ServiceLocator exists in PyNast.core
from PyNast.core.services.locator import ServiceLocator, Lifetime

# Import the configuration functions and the main service
from PyNast.ResponseAdapter.config import (
    adapter_service_locator,
    config_response_adapter_service,
    configure_section_builder_factory,
    configure_response_profile_registry,
    configure_profile_fetcher,
    configure_display_section_assembler,
    configure_metadata_enricher,
    configure_error_translator,
    ADAPTER_COMP_KEYS
)
from PyNast.ResponseAdapter.services import ResponseAdapterService

# Import models for creating test data
from PyNast.ResponseAdapter.models import (
    InternalSuccessResponse,
    GenericPayload,
    ClientSuccessResponse
)


class TestConfigAndServiceIntegration(unittest.TestCase):
    """
    Integration test to verify that the configuration logic in `config.py`
    correctly sets up the `ResponseAdapterService` and that the service
    functions as expected.
    """

    def setUp(self):
        """
        Set up a fully configured environment using the manifest-driven AdapterConfig.
        """
        # 1. Import the new configuration components
        from PyNast.ResponseAdapter.services import AdapterConfig
        from PyNast.ResponseAdapter.config2 import COMPONENT_MANIFEST
        from PyNast.ResponseAdapter.config_keys import CoreServices, RegistryManagers
        from PyNast.ResponseAdapter.profiles.v3.factory import ResponseProfileFactory
        from .mock_profile import project_health_dashboard_profile

        # 2. Instantiate and configure AdapterConfig using the manifest
        adapter_config = AdapterConfig()
        adapter_config.configure(COMPONENT_MANIFEST)

        # 3. Get the fully configured service
        self.service = adapter_config.get_configured_service()

        # 4. Get the profile manager from the locator to register the test profile
        registry_service = adapter_config._locator.resolve(CoreServices.REGISTRY_SERVICE)
        profile_manager = registry_service.get_manager(RegistryManagers.PROFILES)

        # 5. Define and register a sample response profile for testing
        self.test_profile_name = "ProjectHealthDashboardProfile"
        self.test_profile_data = project_health_dashboard_profile

        # Register the profile using the new factory-based method
        profile_manager.register(
            name=self.test_profile_name,
            factory=ResponseProfileFactory.from_dict,
            payload=self.test_profile_data
        )


    def tearDown(self):
        """
        Clean up by resetting the singleton instance.
        """
        ResponseAdapterService._instance = None

    def test_service_is_configured_and_can_adapt_response(self):
        """
        Tests the full pipeline from getting the service instance to adapting
        a response using the configuration.
        """
        # 1. Get the configured service instance
        service = ResponseAdapterService.get_instance()
        self.assertTrue(service._is_configured, "Service should be marked as configured")
        self.assertIsNotNone(service._adapter, "Adapter should be instantiated")

        # 2. Create a sample internal response that matches the test profile
        internal_response = InternalSuccessResponse(
            payload=GenericPayload(data={"message": "Hello from the test!"}),
            metadata={"response_profile": self.test_profile_name}
        )

        # 3. Execute the adaptation process
        client_response = service.adapt(internal_response)

        # 4. Assert the output
        self.assertIsInstance(
            client_response,
            ClientSuccessResponse,
            "Response should be a ClientSuccessResponse"
        )
        self.assertEqual(client_response.action_name, "Unknown", "Default action name should be set")
        self.assertEqual(len(client_response.display), 1, "There should be one display section")
        
        # 5. Assert section content
        welcome_section = client_response.display[0]
        self.assertEqual(welcome_section.view_type, "card_view")
        # The data should be the resolved message from the payload
        self.assertEqual(welcome_section.content, "Hello from the test!")
        self.assertEqual(welcome_section.title, "Welcome!")


if __name__ == '__main__':
    unittest.main()
