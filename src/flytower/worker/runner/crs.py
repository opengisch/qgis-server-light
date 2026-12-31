import logging
from collections.abc import MutableMapping

from qgis.core import QgsApplication, QgsCoordinateReferenceSystem
from xsdata.formats.dataclass.serializers import JsonSerializer

from flytower.crs import create_crs
from flytower.interface.job.common.output import JobResult
from flytower.interface.job.crs.input import JobInfoCrs
from flytower.interface.job.crs.output import CrsCollection
from flytower.worker.runner.common import JobContext, Runner


class CrsRunner(Runner):
    """Resolves crs identifiers, it needs neither a map nor layers."""

    job_info_class = JobInfoCrs

    def __init__(
        self,
        qgis: QgsApplication,
        context: JobContext,
        job_info: JobInfoCrs,
        layer_cache: MutableMapping | None = None,
    ) -> None:
        self.qgis = qgis
        self.context = context
        self.job_info = job_info

    def run(self):
        crs_collection = CrsCollection()
        for identifier in self.job_info.job.identifiers:
            crs = QgsCoordinateReferenceSystem.fromOgcWmsCrs(identifier)
            if not crs.isValid():
                raise RuntimeError(f"Crs `{identifier}` is not valid")
            crs_collection.crs.append(create_crs(crs))
            logging.info(f" Resolved crs `{identifier}`")
        return JobResult(
            id=self.job_info.id,
            data=JsonSerializer().render(crs_collection).encode(),
            content_type="application/flytower.interface.qgis.CrsCollection",
        )
