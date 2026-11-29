import pytest
from xsdata.formats.dataclass.parsers import JsonParser
from xsdata.formats.dataclass.serializers import JsonSerializer

from qgis_server_light.interface.job.common.input import (
    QslJobInfoParameter,
    QslJobLayer,
    QslJobParameter,
)
from qgis_server_light.interface.job.process.input import (
    ExecuteInput,
    ExecuteOutput,
    Format,
    QslJobInfoExecuteProcess,
    QslJobParameterExecuteProcess,
)
from tests.base.dataclass_test import DataclassTest


class TestExecuteInput(DataclassTest):
    field_defs = [
        ("id", str),
        ("value", list[QslJobLayer | str | int | float | bool]),
    ]
    field_default_factories = [
        ("value", list),
    ]
    dataclass_to_test = ExecuteInput

    def test_instantiation(self):
        execute_input = ExecuteInput(id="DISTANCE", value=[1.5])
        assert execute_input.id == "DISTANCE"
        # a single value is a list with one entry as well
        assert execute_input.value == [1.5]


class TestFormat(DataclassTest):
    field_defs = [
        ("media_type", str),
    ]
    dataclass_to_test = Format

    def test_instantiation(self):
        assert Format(media_type="application/flatgeobuf").media_type == "application/flatgeobuf"

    def test_serialized_name(self):
        # on the wire it is named like in the execute request of OGC API - Processes
        assert JsonSerializer().render(Format(media_type="text/html")) == (
            '{"mediaType": "text/html"}'
        )


class TestExecuteOutput(DataclassTest):
    field_defs = [
        ("id", str),
        ("format", Format),
    ]
    dataclass_to_test = ExecuteOutput

    def test_instantiation(self):
        execute_output = ExecuteOutput(id="OUTPUT", format=Format("application/geo+json"))
        assert execute_output.id == "OUTPUT"
        assert execute_output.format.media_type == "application/geo+json"


class TestQslJobParameterExecuteProcess(DataclassTest):
    field_defs = [
        ("process_id", str),
        ("inputs", list[ExecuteInput]),
        ("outputs", list[ExecuteOutput]),
    ]
    field_default_factories = [
        ("inputs", list),
        ("outputs", list),
    ]
    dataclass_to_test = QslJobParameterExecuteProcess

    def test_super(self):
        assert issubclass(QslJobParameterExecuteProcess, QslJobParameter)

    def test_instantiation(self):
        job_parameter = QslJobParameterExecuteProcess(process_id="native:centroids")
        assert job_parameter.process_id == "native:centroids"
        assert job_parameter.inputs == []
        assert job_parameter.outputs == []


class TestQslJobInfoExecuteProcess(DataclassTest):
    field_defs = [
        ("job", QslJobParameterExecuteProcess),
    ]
    dataclass_to_test = QslJobInfoExecuteProcess

    def test_super(self):
        assert issubclass(QslJobInfoExecuteProcess, QslJobInfoParameter)

    @pytest.mark.parametrize(
        "job_info",
        [
            # a process without any input
            QslJobInfoExecuteProcess(
                id="my_cool_id",
                type="QslJobInfoExecuteProcess",
                job=QslJobParameterExecuteProcess(process_id="native:centroids"),
            ),
            # one layer and a literal of each type, the output in a chosen format
            QslJobInfoExecuteProcess(
                id="my_cool_id",
                type="QslJobInfoExecuteProcess",
                job=QslJobParameterExecuteProcess(
                    process_id="native:buffer",
                    inputs=[
                        ExecuteInput(
                            "INPUT",
                            [
                                QslJobLayer(
                                    id="placenames",
                                    name="placenames",
                                    source='{"path": "placenames.gpkg"}',
                                    remote=False,
                                    folder_name="data",
                                    driver="ogr",
                                )
                            ],
                        ),
                        ExecuteInput("DISTANCE", [1.5]),
                        ExecuteInput("SEGMENTS", [5]),
                        ExecuteInput("END_CAP_STYLE", ["Round"]),
                        ExecuteInput("DISSOLVE", [True]),
                    ],
                    outputs=[ExecuteOutput("OUTPUT", Format("application/flatgeobuf"))],
                ),
            ),
            # several layers of different kinds in one input taking multiple layers
            QslJobInfoExecuteProcess(
                id="my_cool_id",
                type="QslJobInfoExecuteProcess",
                job=QslJobParameterExecuteProcess(
                    process_id="native:exportlayersinformation",
                    inputs=[
                        ExecuteInput(
                            "LAYERS",
                            [
                                QslJobLayer(
                                    id="placenames",
                                    name="placenames",
                                    source='{"path": "placenames.gpkg"}',
                                    remote=False,
                                    folder_name="data",
                                    driver="ogr",
                                ),
                                QslJobLayer(
                                    id="buildings",
                                    name="buildings",
                                    source='{"path": "bui20220630.tif"}',
                                    remote=False,
                                    folder_name="data",
                                    driver="gdal",
                                ),
                            ],
                        ),
                    ],
                ),
            ),
        ],
    )
    def test_json_roundtrip(self, job_info):
        # the dispatcher writes the job info as JSON into redis, the worker has to get
        # back exactly what was sent, layers and literals keep their type
        job_info_json = JsonSerializer().render(job_info)
        assert JsonParser().from_string(job_info_json, QslJobInfoExecuteProcess) == job_info
