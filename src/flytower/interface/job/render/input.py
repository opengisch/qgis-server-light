from dataclasses import dataclass, field

from flytower.interface.common import BBox
from flytower.interface.job.common.input import (
    JobInfoParameter,
    JobLayer,
    JobParameter,
)


@dataclass(kw_only=True)
class JobParameterRender(JobParameter):
    """A runner to be rendered as an image"""

    layers: list[JobLayer] = field(metadata={"type": "Element"})
    bbox: BBox = field(metadata={"type": "Element"})
    crs: str = field(metadata={"type": "Element"})
    width: int = field(metadata={"type": "Element"})
    height: int = field(metadata={"type": "Element"})
    dpi: int | None = field(default=None, metadata={"type": "Element"})
    format: str = field(default="image/png", metadata={"type": "Element"})

    def get_layer_by_name(self, name: str) -> JobLayer:
        for layer in self.layers:
            if layer.name == name:
                return layer
        raise LookupError(f'No layer with name "{name}" was found."')


@dataclass
class JobInfoRender(JobInfoParameter):
    job: JobParameterRender = field(metadata={"type": "Element", "required": True})
