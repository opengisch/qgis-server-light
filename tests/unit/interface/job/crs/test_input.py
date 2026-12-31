from flytower.interface.job.common.input import (
    JobInfoParameter,
    JobParameter,
)
from flytower.interface.job.crs.input import JobInfoCrs, JobParameterCrs
from tests.base.dataclass_test import DataclassTest


class TestJobParameterCrs(DataclassTest):
    field_defs = [
        ("identifiers", list[str]),
    ]
    dataclass_to_test = JobParameterCrs

    def test_instantiation(self):
        job_param = JobParameterCrs(identifiers=["EPSG:4326", "urn:ogc:def:crs:EPSG::2056"])
        assert job_param.identifiers == ["EPSG:4326", "urn:ogc:def:crs:EPSG::2056"]

    def test_super(self):
        assert issubclass(JobParameterCrs, JobParameter)


class TestJobInfoCrs(DataclassTest):
    field_defs = [
        ("job", JobParameterCrs),
    ]
    dataclass_to_test = JobInfoCrs

    def test_instantiation(self):
        job_info = JobInfoCrs(
            id="lsadjlajs",
            type=JobInfoCrs.__name__,
            job=JobParameterCrs(identifiers=["EPSG:4326"]),
        )
        assert isinstance(job_info.job, JobParameterCrs)

    def test_super(self):
        assert issubclass(JobInfoCrs, JobInfoParameter)
