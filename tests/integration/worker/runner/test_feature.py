import json
import uuid

import pytest
from PyQt5.QtXml import QDomDocument
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsGeometry,
    QgsRectangle,
    QgsVectorLayer,
)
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
from qgis_server_light.worker.runner.feature import GetFeatureRunner, filter_rect

# envelopes in EPSG:4326, easting/northing: around switzerland, its west and its east
SWITZERLAND = ("5 45", "11 48")
WEST = ("5 45", "7.5 48")
EAST = ("8.5 45", "11 48")
NAMED_BERN = (
    "<PropertyIsEqualTo><ValueReference>name</ValueReference>"
    "<Literal>Bern</Literal></PropertyIsEqualTo>"
)


def _bbox(corners: tuple[str, str], srs_name: str = "EPSG:4326") -> str:
    lower_corner, upper_corner = corners
    return (
        "<BBOX><ValueReference>geom</ValueReference>"
        f'<gml:Envelope srsName="{srs_name}">'
        f"<gml:lowerCorner>{lower_corner}</gml:lowerCorner>"
        f"<gml:upperCorner>{upper_corner}</gml:upperCorner>"
        "</gml:Envelope></BBOX>"
    )


def _filter(content: str) -> str:
    # same namespace mapping as georama renders the filter
    return (
        '<Filter xmlns="http://www.opengis.net/fes/2.0" '
        f'xmlns:gml="http://www.opengis.net/gml/3.2">{content}</Filter>'
    )


def _placenames_job_layer() -> QslJobLayer:
    return QslJobLayer(
        id=str(uuid.uuid4()),
        name="test-local-gpkg",
        source=json.dumps(
            OgrSource(path="placenames.gpkg", layer_name="placenames").to_qgis_decoded_uri
        ),
        remote=False,
        folder_name="data",
        driver="ogr",
    )


def _matched(qgis_app, data_path, definition: str) -> int:
    job_info = QslJobInfoFeature(
        id=str(uuid.uuid4()),
        type=QslJobInfoFeature.__name__,
        job=QslJobParameterFeature(
            queries=[
                FeatureQuery(
                    layers=[_placenames_job_layer()],
                    filter=OgcFilterFES20(definition=definition),
                )
            ],
        ),
    )
    result = GetFeatureRunner(qgis_app, JobContext(base_path=data_path), job_info, {}).run()
    return JsonParser().from_bytes(result.data, QueryCollection).numbers_matched or 0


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

    def test_bbox_and_bbox_matches_the_inner_one(self, qgis_app, data_path):
        # the filter rect is taken from the first BBOX of the And, the expression keeps both
        west = _matched(qgis_app, data_path, _filter(_bbox(WEST)))
        both = _matched(
            qgis_app, data_path, _filter(f"<And>{_bbox(SWITZERLAND)}{_bbox(WEST)}</And>")
        )

        assert 0 < west < 93
        assert both == west

    def test_bbox_or_bbox_matches_both(self, qgis_app, data_path):
        # a BBOX under Or must not narrow the request to its rectangle
        west = _matched(qgis_app, data_path, _filter(_bbox(WEST)))
        east = _matched(qgis_app, data_path, _filter(_bbox(EAST)))
        either = _matched(qgis_app, data_path, _filter(f"<Or>{_bbox(WEST)}{_bbox(EAST)}</Or>"))

        assert west > 0
        assert east > 0
        assert either == west + east

    def test_bbox_and_not_bbox_matches_the_difference(self, qgis_app, data_path):
        # the filter rect is taken from the plain BBOX of the And, never from the negated one
        west = _matched(qgis_app, data_path, _filter(_bbox(WEST)))
        rest = _matched(
            qgis_app,
            data_path,
            _filter(f"<And><Not>{_bbox(WEST)}</Not>{_bbox(SWITZERLAND)}</And>"),
        )

        assert 0 < west < 93
        assert rest == 93 - west


class TestFilterRect:
    @pytest.fixture
    def layer(self, qgis_app, data_path):
        layer = QgsVectorLayer(f"{data_path}/data/placenames.gpkg|layername=placenames", "", "ogr")
        assert layer.isValid()
        return layer

    @staticmethod
    def _rect(definition: str, layer: QgsVectorLayer) -> QgsRectangle | None:
        document = QDomDocument()
        document.setContent(definition)
        return filter_rect(document.documentElement(), layer)

    def test_bbox_in_the_crs_of_the_layer(self, layer):
        assert layer.crs().authid() == "EPSG:2056"
        rect = self._rect(
            _filter(_bbox(("2600000 1200000", "2601000 1201000"), "EPSG:2056")), layer
        )

        assert rect == QgsRectangle(2600000, 1200000, 2601000, 1201000)

    @pytest.mark.parametrize(
        "srs_name, corners",
        [
            ("EPSG:4326", SWITZERLAND),
            ("urn:ogc:def:crs:EPSG::4326", ("45 5", "48 11")),
            ("http://www.opengis.net/def/crs/EPSG/0/4326", ("45 5", "48 11")),
        ],
    )
    def test_bbox_transformed_in_the_axis_order_of_its_srs_name(self, layer, srs_name, corners):
        rect = self._rect(_filter(_bbox(corners, srs_name)), layer)

        # switzerland in EPSG:4326 easting/northing, whatever the axis order of the srsName
        expected = QgsCoordinateTransform(
            QgsCoordinateReferenceSystem("EPSG:4326"), layer.crs(), layer.transformContext()
        ).transformBoundingBox(QgsRectangle(5, 45, 11, 48))
        assert rect.toString(0) == expected.toString(0)

    def test_bbox_in_a_top_level_and(self, layer):
        rect = self._rect(_filter(f"<And>{NAMED_BERN}{_bbox(SWITZERLAND)}</And>"), layer)

        assert rect is not None

    def test_bbox_beside_a_negated_one(self, layer):
        rect = self._rect(
            _filter(f"<And><Not>{_bbox(WEST)}</Not>{_bbox(SWITZERLAND)}</And>"), layer
        )

        assert rect == self._rect(_filter(_bbox(SWITZERLAND)), layer)

    @pytest.mark.parametrize(
        "content",
        [
            f"<Or>{_bbox(WEST)}{_bbox(EAST)}</Or>",
            f"<Not>{_bbox(WEST)}</Not>",
            NAMED_BERN,
            # a BBOX nested under Or or Not, at any depth
            f"<And><Not>{_bbox(WEST)}</Not>{NAMED_BERN}</And>",
            f"<And><Or>{_bbox(WEST)}{NAMED_BERN}</Or>{NAMED_BERN}</And>",
            f"<Not><And>{_bbox(WEST)}{NAMED_BERN}</And></Not>",
            f"<Or><And>{_bbox(WEST)}{NAMED_BERN}</And>{NAMED_BERN}</Or>",
        ],
        ids=["or", "not", "no-bbox", "and-not", "and-or", "not-and", "or-and"],
    )
    def test_no_rect_unless_every_feature_matches_the_bbox(self, layer, content):
        assert self._rect(_filter(content), layer) is None
