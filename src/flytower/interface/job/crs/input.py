from dataclasses import dataclass, field

from flytower.interface.job.common.input import (
    JobInfoParameter,
    JobParameter,
)


@dataclass
class JobParameterCrs(JobParameter):
    """Resolves crs identifiers into the full crs information as QGIS knows it. This way
    consuming applications get all identifiers and the axis order without own crs
    knowledge.

    Attributes:
        identifiers: The crs identifiers to resolve, e.g. `EPSG:4326`, URN or URI notation.
    """

    identifiers: list[str] = field(metadata={"type": "Element"})


@dataclass
class JobInfoCrs(JobInfoParameter):
    job: JobParameterCrs = field(metadata={"type": "Element"})
