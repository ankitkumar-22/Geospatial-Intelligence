from dataclasses import dataclass, field
from typing import Protocol, Any


@dataclass
class AOI:
    geometry: dict  # GeoJSON polygon/rectangle


@dataclass
class ModuleResult:
    geojson: dict = field(default_factory=dict)   # features to draw on the map
    stats: dict = field(default_factory=dict)     # numbers for the dashboard
    layers: list[str] = field(default_factory=list)  # rasters/tiles to display
    provenance: dict = field(default_factory=dict)   # which sources + dates were used


class Module(Protocol):
    id: str
    name: str
    required_tools: list[str]

    def run(self, aoi: AOI, params: dict[str, Any]) -> ModuleResult: ...


_REGISTRY: dict[str, Module] = {}


def register(module: Module) -> None:
    _REGISTRY[module.id] = module


def get_module(module_id: str) -> Module | None:
    return _REGISTRY.get(module_id)


def list_modules() -> list[dict[str, Any]]:
    return [
        {"id": m.id, "name": m.name, "required_tools": m.required_tools}
        for m in _REGISTRY.values()
    ]
