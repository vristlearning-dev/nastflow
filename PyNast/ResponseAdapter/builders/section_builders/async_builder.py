from .base_builder import ISectionBuilder as IFluidBuilder # Assuming IFluidBuilder is now ISectionBuilder
from PyNast.ResponseAdapter import registries
from PyNast.ResponseAdapter.models import InternalResponse
from typing import Any

class AsyncBuilder(IFluidBuilder):
    def __init__(self, response: InternalResponse):
        self.response = response
        self._resolver_name = None
        self._resolver_kwargs = {}
        self._transformer_name = None
        self._transformer_kwargs = {}
        self._schema_name = None
        self._schema_kwargs = {}
        self._factory_name = None
        self._factory_kwargs = {}

    def with_resolver(self, resolver_name: str, **kwargs) -> "AsyncBuilder":
        self._resolver_name = resolver_name
        self._resolver_kwargs = kwargs
        return self

    def with_transformer(self, transformer_name: str, **kwargs) -> "AsyncBuilder":
        self._transformer_name = transformer_name
        self._transformer_kwargs = kwargs
        return self

    def with_schema(self, schema_name: str, **kwargs) -> "AsyncBuilder":
        self._schema_name = schema_name
        self._schema_kwargs = kwargs
        return self
    
    def with_factory(self, factory_name: str, **kwargs) -> "AsyncBuilder":
        self._factory_name = factory_name
        self._factory_kwargs = kwargs
        return self

    async def build(self) -> Any:
        # 1. Resolve Data
        resolver = registries.DataSourceResolverRegistry.get(self._resolver_name)(self.response, **self._resolver_kwargs)
        resolved_data = await resolver.aresolve()

        # 2. Transform Data
        if self._transformer_name:
            transformer = registries.ResponseIOTransformerRegistry.get(self._transformer_name)
            transformed_data = await transformer.atransform(resolved_data, **self._transformer_kwargs)
        else:
            transformed_data = resolved_data

        # 3. Get Schema and Factory
        SchemaClass = registries.SchemaRegistry.get(self._schema_name)
        factory = registries.SectionFactoryRegistry.get(self._factory_name)

        # 4. Create Section using Factory
        return await factory.acreate_section(
            data=transformed_data,
            schema_config={"schema_class": SchemaClass, **self._schema_kwargs},
            view_config=self._factory_kwargs
        )