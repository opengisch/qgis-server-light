import logging
from collections.abc import MutableMapping
from typing import Any

from PyQt5.QtXml import QDomDocument, QDomElement
from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsFeatureRequest,
    QgsMapLayer,
    QgsOgcUtils,
    QgsRectangle,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import NULL
from xsdata.formats.dataclass.serializers import JsonSerializer

from qgis_server_light.interface.common import Crs
from qgis_server_light.interface.job.common.input import QslJobLayer
from qgis_server_light.interface.job.common.output import JobResult
from qgis_server_light.interface.job.feature.input import QslJobInfoFeature
from qgis_server_light.interface.job.feature.output import (
    Attribute,
    Feature,
    FeatureCollection,
    Geometry,
    QueryCollection,
)
from qgis_server_light.worker.qgis_type_serializer import register_converters_at_runtime
from qgis_server_light.worker.runner.common import JobContext, MapRunner

# srsName prefixes whose axes are in the order of the crs definition (latitude first in EPSG:4326),
# as opposed to the EPSG:XXXX form which is always easting/northing
AXIS_ORDER_PREFIXES = (
    "urn:",
    "http://www.opengis.net/def/crs/",
    "https://www.opengis.net/def/crs/",
)


def _child_elements(element: QDomElement) -> list[QDomElement]:
    children = []
    node = element.firstChild()
    while not node.isNull():
        if node.isElement():
            children.append(node.toElement())
        node = node.nextSibling()
    return children


def _local_name(element: QDomElement) -> str:
    # the filter document is parsed without namespace processing, the prefix stays in the tag name
    return element.tagName().rpartition(":")[2]


def filter_rect(filter_element: QDomElement, layer: QgsVectorLayer) -> QgsRectangle | None:
    """The rectangle of a BBOX every feature of the filter has to match, in the crs of the layer.

    A BBOX qualifies when it is the filter itself or a direct operand of its top level And. A BBOX
    under Or or Not does not, nor does a filter without BBOX: None is returned for them.

    Set as the filter rect of the feature request, it lets providers narrow the request on their
    spatial index (`&&` in PostGIS), which they cannot do from the `intersects_bbox` expression the
    filter is transformed to. The expression stays the authoritative check.

    Args:
        filter_element: The root element of the FES 2.0 filter.
        layer: The layer the filter is applied to.

    Returns:
        The rectangle or None.
    """
    operands = _child_elements(filter_element)
    if len(operands) == 1 and _local_name(operands[0]) == "And":
        operands = _child_elements(operands[0])
    elif len(operands) != 1:
        return None
    bbox = next((operand for operand in operands if _local_name(operand) == "BBOX"), None)
    if bbox is None:
        return None
    envelope = next(
        (child for child in _child_elements(bbox) if _local_name(child) == "Envelope"), None
    )
    if envelope is None:
        return None
    corners = {_local_name(child): child.text().split() for child in _child_elements(envelope)}
    try:
        x_min, y_min = (float(value) for value in corners["lowerCorner"])
        x_max, y_max = (float(value) for value in corners["upperCorner"])
    except (KeyError, ValueError):
        return None
    srs_name = envelope.attribute("srsName")
    crs = QgsCoordinateReferenceSystem.fromOgcWmsCrs(srs_name) if srs_name else layer.crs()
    if not crs.isValid():
        return None
    if srs_name.startswith(AXIS_ORDER_PREFIXES) and crs.hasAxisInverted():
        x_min, y_min, x_max, y_max = y_min, x_min, y_max, x_max
    rect = QgsRectangle(x_min, y_min, x_max, y_max)
    if crs != layer.crs():
        transform = QgsCoordinateTransform(crs, layer.crs(), layer.transformContext())
        rect = transform.transformBoundingBox(rect)
    return rect


class GetFeatureRunner(MapRunner):
    job_info_class = QslJobInfoFeature

    def __init__(
        self,
        qgis: QgsApplication,
        context: JobContext,
        job_info: QslJobInfoFeature,
        layer_cache: MutableMapping | None = None,
        layer_style_cache: set | None = None,
    ) -> None:
        super().__init__(qgis, context, job_info, layer_cache)

    def _clean_attribute(self, attribute_value: Any, idx: int, layer: QgsVectorLayer):
        if attribute_value == NULL:
            return None
        return attribute_value

    def _clean_attributes(self, attributes, layer):
        return [self._clean_attribute(attr, idx, layer) for idx, attr in enumerate(attributes)]

    def _load_style(self, qgs_layer: QgsMapLayer, job_layer_definition: QslJobLayer):
        logging.info(" ✓ Omit style loading on WFS layer operation.")

    @staticmethod
    def _destination_crs(crs: Crs | None) -> QgsCoordinateReferenceSystem | None:
        if crs is None:
            return None
        # the identifiers are equivalent, the first one present is taken
        identifier = crs.ogc_urn or crs.ogc_uri or crs.auth_id
        destination_crs = QgsCoordinateReferenceSystem.fromOgcWmsCrs(identifier or "")
        if not destination_crs.isValid():
            raise RuntimeError(f"Crs `{crs}` of the query is not valid")
        return destination_crs

    def run(self):
        query_collection = QueryCollection()
        numbers_matched = 0
        for query in self.job_info.job.queries:
            # we need to reset this because we want always only the layers related to
            # the current query
            self.map_layers = []
            wfs_filter = query.filter
            destination_crs = self._destination_crs(query.crs)
            for job_layer_definition in query.layers:
                self._provide_layer(job_layer_definition)

            for job_layer_definition, layer in zip(query.layers, self.map_layers, strict=True):
                feature_collection = FeatureCollection(job_layer_definition.id)
                query_collection.feature_collections.append(feature_collection)
                if isinstance(layer, QgsVectorLayer):
                    if wfs_filter is not None and wfs_filter.definition is not None:
                        logging.info(" QslJobLayer is filtered by:")
                        logging.info(f" {wfs_filter.definition}")
                        filter_doc = QDomDocument()
                        filter_doc.setContent(wfs_filter.definition)
                        # This is not correct in the WFS 2.0 way. We apply a filter
                        # to a job_layer_definition. But WFS 2.0
                        # allows filters on multiple layers.
                        # The layer is used to type literals by the field types.
                        expression = QgsOgcUtils.expressionFromOgcFilter(
                            filter_doc.documentElement(),
                            QgsOgcUtils.FilterVersion.FILTER_FES_2_0,
                            layer,
                        )
                        logging.info(
                            f" This was transformed to the QGIS expression "
                            f"(valid: {expression.isValid()})"
                        )
                        logging.info(f" '{expression.dump()}'")
                        feature_request = QgsFeatureRequest(expression)
                        # geom_from_gml takes the layer out of the expression context to
                        # transform geometry literals with srsName into the layer crs
                        feature_request.setExpressionContext(
                            QgsExpressionContext(
                                QgsExpressionContextUtils.globalProjectLayerScopes(layer)
                            )
                        )
                        # the provider narrows the request on its spatial index by the BBOX,
                        # instead of reading every feature to evaluate the expression on
                        rect = filter_rect(filter_doc.documentElement(), layer)
                        if rect is not None:
                            logging.info(f" Narrowed to the rectangle {rect.toString()}")
                            feature_request.setFilterRect(rect)
                    else:
                        feature_request = QgsFeatureRequest()
                    if destination_crs is not None:
                        # filter expressions are still evaluated in the layer crs, only
                        # the returned geometries are transformed
                        feature_request.setDestinationCrs(destination_crs, layer.transformContext())
                    feature_iterator = layer.getFeatures(feature_request)
                    if not feature_iterator.isValid():
                        self._raise_on_layer_errors({layer.id(): "Data source invalid"})
                    layer_features = list(feature_iterator)
                    numbers_matched += len(layer_features)
                    logging.info(f" Found {len(layer_features)} features")
                    if self.job_info.job.count:
                        layer_features = layer_features[
                            self.job_info.job.start_index : self.job_info.job.start_index
                            + self.job_info.job.count
                        ]
                    for layer_feature in layer_features:
                        property_list = zip(
                            layer_feature.fields().names(),
                            self._clean_attributes(layer_feature.attributes(), layer),
                            strict=True,
                        )
                        feature = Feature(
                            geometry=Geometry(
                                value=bytes(layer_feature.geometry().asWkb()),
                            )
                        )
                        feature_collection.features.append(feature)
                        for name, value in property_list:
                            feature.attributes.append(Attribute(name=name, value=value))
                else:
                    raise RuntimeError(
                        f"QslJobLayer type `{layer.type().name}` of layer "
                        f"`{layer.shortName()}` not supported by GetFeatureInfo"
                    )
        if numbers_matched > 0:
            query_collection.numbers_matched = numbers_matched
        with register_converters_at_runtime():
            data = JsonSerializer().render(query_collection).encode()
            return JobResult(
                id=self.job_info.id,
                data=data,
                content_type="application/qgis-server-light.interface.qgis.QueryCollection",
            )
