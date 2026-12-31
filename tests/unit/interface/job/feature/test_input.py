from flytower.interface.common import BaseInterface, Crs
from flytower.interface.job.common.input import (
    JobInfoParameter,
    JobLayer,
    JobParameter,
    OgcFilterFES20,
)
from flytower.interface.job.feature.input import (
    FeatureQuery,
    JobInfoFeature,
    JobParameterFeature,
)
from tests.base.dataclass_test import DataclassTest


class TestFeatureQuery(DataclassTest):
    field_defs = [
        ("layers", list[JobLayer]),
        ("aliases", list[str]),
        ("filter", OgcFilterFES20),
        ("crs", Crs | None),
    ]
    field_defaults = [
        ("filter", None),
        ("crs", None),
    ]
    field_default_factories = [
        ("aliases", list),
    ]
    dataclass_to_test = FeatureQuery

    def test_instantiation(self):
        feature_query = FeatureQuery(
            layers=[
                JobLayer(
                    id="adkjfoiewjd",
                    name="test",
                    source="x.y.z",
                    remote=False,
                    folder_name="data",
                    driver="ogr",
                )
            ],
            aliases=["aliased-layer-name"],
            filter=OgcFilterFES20(definition="djfiewjföljdafjaie"),
        )
        assert isinstance(feature_query.layers, list)
        assert isinstance(feature_query.layers[0], JobLayer)
        assert isinstance(feature_query.aliases, list)
        assert isinstance(feature_query.aliases[0], str)
        assert isinstance(feature_query.filter, OgcFilterFES20)

    def test_super(self):
        assert issubclass(FeatureQuery, BaseInterface)


class TestJobParameterFeature(DataclassTest):
    field_defs = [
        ("queries", list[FeatureQuery]),
        ("start_index", int),
        ("count", int | None),
    ]
    field_defaults = [("start_index", 0), ("count", None)]
    dataclass_to_test = JobParameterFeature

    def test_instantiation(self):
        job_param = JobParameterFeature(
            queries=[
                FeatureQuery(
                    layers=[
                        JobLayer(
                            id="adkjfoiewjd",
                            name="test",
                            source="x.y.z",
                            remote=False,
                            folder_name="data",
                            driver="ogr",
                        )
                    ],
                    aliases=["aliased-layer-name"],
                    filter=OgcFilterFES20(definition="djfiewjföljdafjaie"),
                )
            ]
        )
        assert isinstance(job_param.queries, list)
        assert isinstance(job_param.queries[0], FeatureQuery)
        assert job_param.start_index == 0
        assert job_param.count is None

    def test_super(self):
        assert issubclass(JobParameterFeature, JobParameter)


class TestJobInfoFeature(DataclassTest):
    field_defs = [
        ("job", JobParameterFeature),
    ]
    dataclass_to_test = JobInfoFeature

    def test_instantiation(self):
        job_info = JobInfoFeature(
            id="lsadjlajs",
            type=JobInfoFeature.__name__,
            job=JobParameterFeature(
                queries=[
                    FeatureQuery(
                        layers=[
                            JobLayer(
                                id="adkjfoiewjd",
                                name="test",
                                source="x.y.z",
                                remote=False,
                                folder_name="data",
                                driver="ogr",
                            )
                        ],
                        aliases=["aliased-layer-name"],
                        filter=OgcFilterFES20(definition="djfiewjföljdafjaie"),
                    )
                ]
            ),
        )
        assert isinstance(job_info.job, JobParameterFeature)

    def test_super(self):
        assert issubclass(JobInfoFeature, JobInfoParameter)
