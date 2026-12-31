import pytest

from flytower.interface.common import BaseInterface, Style
from flytower.interface.job.common.input import (
    AbstractFilter,
    ExecutionMode,
    JobInfoParameter,
    JobLayer,
    JobParameter,
    JobParameterMapRelated,
    OgcFilter110,
    OgcFilterFES20,
)
from tests.base.dataclass_test import DataclassTest


class TestJobInfoParameter(DataclassTest):
    field_defs = [
        ("id", str),
        ("type", str),
        ("job", JobParameter),
        ("execution_mode", ExecutionMode),
    ]
    field_defaults = [
        ("execution_mode", ExecutionMode.SYNC),
    ]

    dataclass_to_test = JobInfoParameter

    def test_instantiation(
        self,
    ):
        JobInfoParameter.__abstractmethods__ = set()
        instance = JobInfoParameter(
            id="abc",
            type=JobInfoParameter.__name__,
            job=JobParameter(),
        )
        assert instance.id == "abc"
        assert instance.type == "JobInfoParameter"
        assert isinstance(instance.job, JobParameter)

    @pytest.mark.parametrize(
        "execution_mode,expected",
        [
            (ExecutionMode.SYNC, "notification_sync"),
            (ExecutionMode.ASYNC, "notification_async"),
        ],
    )
    def test_channel_name(self, execution_mode, expected):
        JobInfoParameter.__abstractmethods__ = set()
        instance = JobInfoParameter(
            id="abc",
            type=JobInfoParameter.__name__,
            job=JobParameter(),
            execution_mode=execution_mode,
        )
        assert instance.channel_name == expected


class TestJobParameterMapRelated(DataclassTest):
    field_defs = [
        ("svg_paths", list[str]),
    ]
    field_default_factories = [("svg_paths", list)]
    dataclass_to_test = JobParameterMapRelated

    def test_instantiation(self):
        job_param = JobParameterMapRelated(svg_paths=["test/tests/test"])
        assert job_param.svg_paths == ["test/tests/test"]


class TestAbstractFilter(DataclassTest):
    field_defs = [
        ("definition", str),
    ]
    dataclass_to_test = AbstractFilter

    def test_instantiation(self):
        abstract_filter = AbstractFilter(definition="test")
        assert abstract_filter.definition == "test"

    def test_super(self):
        assert issubclass(AbstractFilter, BaseInterface)

    def test_configured_shortened_fields(self):
        abstract_filter = AbstractFilter(definition="abcd")
        assert abstract_filter.shortened_fields == {"definition"}


class TestOgcFilter110:
    def test_super(self):
        assert issubclass(OgcFilter110, AbstractFilter)


class TestOgcFilterFES20:
    def test_super(self):
        assert issubclass(OgcFilterFES20, AbstractFilter)


class TestJobLayer(DataclassTest):
    field_defs = [
        ("id", str),
        ("name", str),
        ("source", str),
        ("remote", bool),
        ("folder_name", str),
        ("driver", str),
        ("style", Style | None),
        ("filter", OgcFilter110 | OgcFilterFES20 | None),
    ]
    field_defaults = [("style", None), ("filter", None)]
    dataclass_to_test = JobLayer

    def test_instantiation(self):
        job_layer = JobLayer(
            id="abcd",
            name="test",
            source="sourcestring",
            remote=False,
            folder_name="data",
            driver="ogr",
            style=Style(name="x", definition="xskdjaljl"),
            filter=OgcFilter110(definition="<xml>filterdefinition</xml>"),
        )
        assert job_layer.id == "abcd"
        assert job_layer.name == "test"
        assert job_layer.source == "sourcestring"
        assert not job_layer.remote
        assert job_layer.folder_name == "data"
        assert job_layer.driver == "ogr"
        assert isinstance(job_layer.style, Style)
        assert isinstance(job_layer.filter, OgcFilter110)

    def test_super(self):
        assert issubclass(JobLayer, BaseInterface)

    def test_configured_redacted_fields(self):
        job_layer = JobLayer(
            id="abcd",
            name="test",
            source="sourcestring",
            remote=False,
            folder_name="data",
            driver="ogr",
        )
        assert job_layer.redacted_fields == {"source"}
