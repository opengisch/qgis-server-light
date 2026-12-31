import pytest

from flytower.interface.common import BBox
from flytower.interface.job.common.input import (
    JobInfoParameter,
    JobLayer,
)
from flytower.interface.job.render.input import (
    JobInfoRender,
    JobParameterRender,
)
from tests.base.dataclass_test import DataclassTest


class TestJobParameterRender(DataclassTest):
    field_defs = [
        ("layers", list[JobLayer]),
        ("bbox", BBox),
        ("crs", str),
        ("width", int),
        ("height", int),
        ("dpi", int | None),
        ("format", str),
    ]
    field_defaults = [
        ("dpi", None),
        ("format", "image/png"),
    ]
    dataclass_to_test = JobParameterRender

    def test_instantiation(self):
        """Check that we can instantiate with some values"""
        job_param = JobParameterRender(
            layers=[
                JobLayer(
                    id="ididid",
                    name="testlayer",
                    source="1.1.1.1",
                    remote=True,
                    folder_name="data",
                    driver="dbio",
                )
            ],
            bbox=BBox(1.0, 2.0, 1.0, 2.0),
            crs="EPSG:4620",
            width=100,
            height=100,
        )

        assert isinstance(job_param.layers, list)
        assert isinstance(job_param.layers[0], JobLayer)
        assert isinstance(job_param.bbox, BBox)
        assert job_param.crs == "EPSG:4620"
        assert job_param.width == 100
        assert job_param.height == 100

    def test_get_dataset_by_name(self):
        job_param = JobParameterRender(
            layers=[
                JobLayer(
                    id="ididid",
                    name="testlayer",
                    source="1.1.1.1",
                    remote=True,
                    folder_name="data",
                    driver="dbio",
                )
            ],
            bbox=BBox(1.0, 2.0, 1.0, 2.0),
            crs="EPSG:4620",
            width=100,
            height=100,
        )
        assert isinstance(job_param.get_layer_by_name("testlayer"), JobLayer)

    def test_get_dataset_by_name_raises(self):
        job_param = JobParameterRender(
            layers=[],
            bbox=BBox(1.0, 2.0, 1.0, 2.0),
            crs="EPSG:4620",
            width=100,
            height=100,
        )
        with pytest.raises(LookupError):
            job_param.get_layer_by_name("testlayer")


class TestJobInfoRender(DataclassTest):
    field_defs = [
        ("job", JobParameterRender),
    ]
    dataclass_to_test = JobInfoRender

    def test_instantiation(self):
        job_info = JobInfoRender(
            id="lsadjlajs",
            type=JobInfoRender.__name__,
            job=JobParameterRender(
                layers=[
                    JobLayer(
                        id="ididid",
                        name="testlayer",
                        source="1.1.1.1",
                        remote=True,
                        folder_name="data",
                        driver="dbio",
                    )
                ],
                bbox=BBox(1.0, 2.0, 1.0, 2.0),
                crs="EPSG:4620",
                width=100,
                height=100,
            ),
        )
        assert isinstance(job_info.job, JobParameterRender)

    def test_super(self):
        assert issubclass(JobInfoRender, JobInfoParameter)
