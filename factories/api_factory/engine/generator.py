from pathlib import Path
from .validator import validate_spec
from adapters.fastapi import FastAPIAdapter

class Generator:
    """Shared dispatcher; new frameworks are added through adapter registration."""
    def __init__(self):
        self.adapters = {"fastapi": FastAPIAdapter()}

    def register_adapter(self, adapter):
        key = adapter.framework.lower()
        if key in self.adapters:
            raise ValueError(f"Adapter already registered: {key}")
        self.adapters[key] = adapter

    def list_templates(self):
        return [adapter.get_template_info() for adapter in self.adapters.values()]

    def validate(self, specification):
        result = validate_spec(specification)
        adapter = self.adapters.get(specification["api"]["framework"].lower())
        if not adapter:
            raise ValueError(f"Unsupported framework: {specification['api']['framework']}")
        adapter.validate(specification)
        return result

    def generate(self, specification, output_dir):
        self.validate(specification)
        adapter = self.adapters[specification["api"]["framework"].lower()]
        return adapter.generate(specification, Path(output_dir))
