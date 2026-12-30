import json
import uuid

import pytest
from qgis.core import QgsGeometry
from xsdata.formats.dataclass.parsers import JsonParser

from qgis_server_light.interface.common import Crs
from qgis_server_light.interface.exporter.extract import OgrSource
from qgis_server_light.interface.job.common.input import OgcFilterFES20, QslJobLayer
from qgis_server_light.interface.job.common.output import JobResult
from qgis_server_light.interface.job.feature.input import (
    FeatureQuery,
    QslJobInfoFeature,
    QslJobParameterFeature,
)
from qgis_server_light.interface.job.feature.output import (
    Feature,
    FeatureCollection,
    QueryCollection,
)
from qgis_server_light.worker.runner.common import JobContext
from qgis_server_light.worker.runner.feature import GetFeatureRunner


class TestFeatureRunnerIntegration:
    @pytest.mark.parametrize(
        "job_layer",
        [
            QslJobLayer(
                id=str(uuid.uuid4()),
                name="test-local-gpkg",
                source=json.dumps(
                    OgrSource(path="placenames.gpkg", layer_name="placenames").to_qgis_decoded_uri
                ),
                remote=False,
                folder_name="data",
                driver="ogr",
            ),
        ],
    )
    def test_features_from_local_source(self, qgis_app, data_path, job_layer):
        job_info = QslJobInfoFeature(
            id=str(uuid.uuid4()),
            type=QslJobInfoFeature.__name__,
            job=QslJobParameterFeature(
                queries=[FeatureQuery(layers=[job_layer])],
            ),
        )

        runner = GetFeatureRunner(
            qgis_app,
            JobContext(base_path=data_path),
            job_info,
            {},
        )
        result = runner.run()
        assert isinstance(result, JobResult)
        assert isinstance(result.data, bytes)
        assert result.id == job_info.id

        data = JsonParser().from_bytes(result.data)
        assert isinstance(data, QueryCollection)
        assert data.numbers_matched == 93
        assert len(data.feature_collections) == 1
        feature_collection = data.feature_collections[0]
        assert isinstance(feature_collection, FeatureCollection)
        assert feature_collection.name == job_layer.id
        assert len(feature_collection.features) > 0
        feature = feature_collection.features[0]
        assert isinstance(feature, Feature)
        assert feature.geometry is not None

    @pytest.mark.parametrize(
        "crs",
        [
            Crs(auth_id="EPSG:4326"),
            Crs(ogc_urn="urn:ogc:def:crs:EPSG::4326"),
            Crs(ogc_uri="http://www.opengis.net/def/crs/EPSG/0/4326"),
        ],
        ids=["auth_id", "ogc_urn", "ogc_uri"],
    )
    def test_features_transformed_to_query_crs(self, qgis_app, data_path, crs):
        job_layer = QslJobLayer(
            id=str(uuid.uuid4()),
            name="test-local-gpkg",
            source=json.dumps(
                OgrSource(path="placenames.gpkg", layer_name="placenames").to_qgis_decoded_uri
            ),
            remote=False,
            folder_name="data",
            driver="ogr",
        )
        job_info = QslJobInfoFeature(
            id=str(uuid.uuid4()),
            type=QslJobInfoFeature.__name__,
            job=QslJobParameterFeature(
                queries=[FeatureQuery(layers=[job_layer], crs=crs)],
            ),
        )

        result = GetFeatureRunner(qgis_app, JobContext(base_path=data_path), job_info, {}).run()

        data = JsonParser().from_bytes(result.data)
        geometry = QgsGeometry()
        geometry.fromWkb(data.feature_collections[0].features[0].geometry.value)
        point = geometry.asPoint()
        # placenames are in switzerland, layer crs is EPSG:2056
        assert 5 < point.x() < 11
        assert 45 < point.y() < 48

    def test_features_invalid_query_crs(self, qgis_app, data_path):
        job_layer = QslJobLayer(
            id=str(uuid.uuid4()),
            name="test-local-gpkg",
            source=json.dumps(
                OgrSource(path="placenames.gpkg", layer_name="placenames").to_qgis_decoded_uri
            ),
            remote=False,
            folder_name="data",
            driver="ogr",
        )
        job_info = QslJobInfoFeature(
            id=str(uuid.uuid4()),
            type=QslJobInfoFeature.__name__,
            job=QslJobParameterFeature(
                queries=[FeatureQuery(layers=[job_layer], crs=Crs(auth_id="EPSG:999999"))],
            ),
        )

        with pytest.raises(RuntimeError):
            GetFeatureRunner(qgis_app, JobContext(base_path=data_path), job_info, {}).run()

    @pytest.mark.parametrize(
        "srs_name, lower_corner, upper_corner",
        [
            ("EPSG:4326", "5 45", "11 48"),
            ("urn:ogc:def:crs:EPSG::4326", "45 5", "48 11"),
        ],
    )
    def test_filter_geometry_in_other_crs_than_layer(
        self, qgis_app, data_path, srs_name, lower_corner, upper_corner
    ):
        job_layer = QslJobLayer(
            id=str(uuid.uuid4()),
            name="test-local-gpkg",
            source=json.dumps(
                OgrSource(path="placenames.gpkg", layer_name="placenames").to_qgis_decoded_uri
            ),
            remote=False,
            folder_name="data",
            driver="ogr",
        )
        # envelope around switzerland in EPSG:4326, layer crs is EPSG:2056, same
        # namespace mapping as georama renders the filter
        definition = (
            '<Filter xmlns="http://www.opengis.net/fes/2.0" '
            'xmlns:gml="http://www.opengis.net/gml/3.2">'
            "<BBOX><ValueReference>geom</ValueReference>"
            f'<gml:Envelope srsName="{srs_name}">'
            f"<gml:lowerCorner>{lower_corner}</gml:lowerCorner>"
            f"<gml:upperCorner>{upper_corner}</gml:upperCorner>"
            "</gml:Envelope></BBOX></Filter>"
        )
        job_info = QslJobInfoFeature(
            id=str(uuid.uuid4()),
            type=QslJobInfoFeature.__name__,
            job=QslJobParameterFeature(
                queries=[
                    FeatureQuery(layers=[job_layer], filter=OgcFilterFES20(definition=definition))
                ],
            ),
        )

        result = GetFeatureRunner(qgis_app, JobContext(base_path=data_path), job_info, {}).run()

        data = JsonParser().from_bytes(result.data)
        assert data.numbers_matched == 93


class TestFeatureRunnerPaging:
    """The placenames layer has 93 features."""

    bbox_filter = (
        '<Filter xmlns="http://www.opengis.net/fes/2.0" '
        'xmlns:gml="http://www.opengis.net/gml/3.2">'
        "<BBOX><ValueReference>geom</ValueReference>"
        '<gml:Envelope srsName="EPSG:4326">'
        "<gml:lowerCorner>5 45</gml:lowerCorner>"
        "<gml:upperCorner>{east} 48</gml:upperCorner>"
        "</gml:Envelope></BBOX></Filter>"
    )
    attribute_filter = (
        '<Filter xmlns="http://www.opengis.net/fes/2.0"><PropertyIsGreaterThan>'
        "<ValueReference>fid</ValueReference><Literal>{fid}</Literal>"
        "</PropertyIsGreaterThan></Filter>"
    )

    @staticmethod
    def get_features(
        qgis_app, data_path, layers, definition=None, crs=None, **paging
    ) -> QueryCollection:
        query_filter = OgcFilterFES20(definition=definition) if definition else None
        job_info = QslJobInfoFeature(
            id=str(uuid.uuid4()),
            type=QslJobInfoFeature.__name__,
            job=QslJobParameterFeature(
                queries=[FeatureQuery(layers=layers, filter=query_filter, crs=crs)], **paging
            ),
        )
        result = GetFeatureRunner(qgis_app, JobContext(base_path=data_path), job_info, {}).run()
        return JsonParser().from_bytes(result.data, QueryCollection)

    @pytest.mark.parametrize(
        "paging, expected",
        [
            ({"count": 10}, slice(0, 10)),
            ({"start_index": 40, "count": 10}, slice(40, 50)),
            ({"start_index": 90, "count": 10}, slice(90, 93)),
            ({"start_index": 83, "count": 10}, slice(83, 93)),
            ({"count": 93}, slice(0, 93)),
            ({"start_index": 93, "count": 10}, slice(0, 0)),
            ({"start_index": 500, "count": 10}, slice(0, 0)),
            ({"start_index": 40}, slice(40, 93)),
            ({"start_index": 500}, slice(0, 0)),
            ({"count": 0}, slice(0, 93)),
        ],
        ids=[
            "first",
            "middle",
            "last_partial",
            "last_full",
            "all_full",
            "at_end",
            "behind_end",
            "start_without_count",
            "behind_end_without_count",
            "count_zero_is_no_limit",
        ],
    )
    def test_page(self, qgis_app, data_path, placenames_layer, paging, expected):
        everything = self.get_features(qgis_app, data_path, [placenames_layer])
        page = self.get_features(qgis_app, data_path, [placenames_layer], **paging)

        assert page.numbers_matched == 93
        assert (
            page.feature_collections[0].features
            == everything.feature_collections[0].features[expected]
        )

    @pytest.mark.parametrize(
        "query",
        [
            {},
            {"definition": attribute_filter.format(fid=20)},
            {"definition": bbox_filter.format(east="8")},
            {"crs": Crs(auth_id="EPSG:4326")},
            {"definition": bbox_filter.format(east="8"), "crs": Crs(auth_id="EPSG:4326")},
        ],
        ids=["plain", "attribute_filter", "bbox_filter", "crs", "bbox_filter_and_crs"],
    )
    def test_pages_add_up(self, qgis_app, data_path, placenames_layer, query):
        everything = self.get_features(qgis_app, data_path, [placenames_layer], **query)
        expected = everything.feature_collections[0].features
        assert everything.numbers_matched == len(expected)
        # a filter has to select a real subset, otherwise it proves nothing
        assert 7 < len(expected) <= 93
        assert (len(expected) < 93) == ("definition" in query)

        features = []
        for start_index in range(0, len(expected), 7):
            page = self.get_features(
                qgis_app, data_path, [placenames_layer], start_index=start_index, count=7, **query
            )
            assert page.numbers_matched == len(expected)
            features.extend(page.feature_collections[0].features)
        assert features == expected

    def test_no_match(self, qgis_app, data_path, placenames_layer):
        data = self.get_features(
            qgis_app,
            data_path,
            [placenames_layer],
            definition=self.attribute_filter.format(fid=100000),
            count=10,
        )
        assert data.numbers_matched == "unknown"
        assert data.feature_collections[0].features == []

    def test_matches_of_layers_are_summed_up(self, qgis_app, data_path, placenames_layer):
        data = self.get_features(
            qgis_app, data_path, [placenames_layer, placenames_layer], start_index=90, count=10
        )
        assert data.numbers_matched == 186
        assert [len(collection.features) for collection in data.feature_collections] == [3, 3]
