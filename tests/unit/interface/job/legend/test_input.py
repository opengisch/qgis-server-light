import pytest

from flytower.interface.job.common.input import (
    JobInfoParameter,
    JobLayer,
)
from flytower.interface.job.legend.input import (
    JobInfoLegend,
    JobParameterLegend,
)
from tests.base.dataclass_test import DataclassTest


class TestJobParameterLegend(DataclassTest):
    field_defs = [
        ("layers", list[JobLayer]),
        ("format", str),
        ("width", int | None),
        ("height", int | None),
        ("dpi", int),
        ("scale", float | None),
        ("layer_title", bool),
    ]
    field_defaults = [
        ("format", "image/png"),
        ("width", None),
        ("height", None),
        ("dpi", 91),
        ("scale", None),
        ("layer_title", False),
    ]
    dataclass_to_test = JobParameterLegend

    def test_instantiation(self):
        job_param = JobParameterLegend(
            layers=[
                JobLayer(
                    id="ididid",
                    name="testlayer",
                    source="1.1.1.1",
                    remote=True,
                    folder_name="data",
                    driver="dbio",
                )
            ]
        )
        assert isinstance(job_param.layers, list)
        assert isinstance(job_param.layers[0], JobLayer)
        assert job_param.format == "image/png"

    def test_get_dataset_by_name(self):
        job_param = JobParameterLegend(
            layers=[
                JobLayer(
                    id="ididid",
                    name="testlayer",
                    source="1.1.1.1",
                    remote=True,
                    folder_name="data",
                    driver="dbio",
                )
            ]
        )
        assert isinstance(job_param.get_layer_by_name("testlayer"), JobLayer)

    def test_get_dataset_by_name_raises(self):
        job_param = JobParameterLegend(layers=[])
        with pytest.raises(LookupError):
            job_param.get_layer_by_name("testlayer")


class TestJobInfoLegend(DataclassTest):
    field_defs = [
        ("job", JobParameterLegend),
    ]
    dataclass_to_test = JobInfoLegend

    def test_instantiation(self):
        job_info = JobInfoLegend(
            id="lsadjlajs",
            type=JobInfoLegend.__name__,
            job=JobParameterLegend(layers=[]),
        )
        assert isinstance(job_info.job, JobParameterLegend)

    def test_super(self):
        assert issubclass(JobInfoLegend, JobInfoParameter)
