import uuid

import pytest
from xsdata.formats.dataclass.parsers import JsonParser

from flytower.interface.common import Crs
from flytower.interface.job.common.output import JobResult
from flytower.interface.job.crs.input import JobInfoCrs, JobParameterCrs
from flytower.interface.job.crs.output import CrsCollection
from flytower.worker.runner.common import JobContext
from flytower.worker.runner.crs import CrsRunner


def create_job_info(identifiers: list[str]) -> JobInfoCrs:
    return JobInfoCrs(
        id=str(uuid.uuid4()),
        type=JobInfoCrs.__name__,
        job=JobParameterCrs(identifiers=identifiers),
    )


class TestCrsRunnerIntegration:
    def test_crs_resolved_in_order(self, qgis_app, data_path):
        job_info = create_job_info(
            [
                "EPSG:3857",
                "urn:ogc:def:crs:EPSG::4326",
                "http://www.opengis.net/def/crs/EPSG/0/2056",
            ]
        )

        result = CrsRunner(qgis_app, JobContext(base_path=data_path), job_info).run()

        assert isinstance(result, JobResult)
        assert result.id == job_info.id
        crs_collection = JsonParser().from_bytes(result.data, CrsCollection)
        assert crs_collection.crs == [
            Crs(
                auth_id="EPSG:3857",
                postgis_srid=3857,
                ogc_uri="http://www.opengis.net/def/crs/EPSG/0/3857",
                ogc_urn="urn:ogc:def:crs:EPSG::3857",
                axis_inverted=False,
            ),
            Crs(
                auth_id="EPSG:4326",
                postgis_srid=4326,
                ogc_uri="http://www.opengis.net/def/crs/EPSG/0/4326",
                ogc_urn="urn:ogc:def:crs:EPSG::4326",
                axis_inverted=True,
            ),
            Crs(
                auth_id="EPSG:2056",
                postgis_srid=2056,
                ogc_uri="http://www.opengis.net/def/crs/EPSG/0/2056",
                ogc_urn="urn:ogc:def:crs:EPSG::2056",
                axis_inverted=False,
            ),
        ]

    @pytest.mark.parametrize("identifier", ["EPSG:999999", "no-crs"])
    def test_invalid_crs(self, qgis_app, data_path, identifier):
        job_info = create_job_info(["EPSG:4326", identifier])

        with pytest.raises(RuntimeError, match=identifier):
            CrsRunner(qgis_app, JobContext(base_path=data_path), job_info).run()
