import json
import uuid

import pytest
from qgis.core import QgsProcessingFeedback
from xsdata.formats.dataclass.parsers import JsonParser

from qgis_server_light.interface.job.common.output import JobResult
from qgis_server_light.interface.job.process.input import (
    ExecuteInput,
    QslJobInfoExecuteProcess,
    QslJobParameterExecuteProcess,
)
from qgis_server_light.interface.job.process.output import (
    ProcessResult,
    Reference,
    ResultOutput,
)
from qgis_server_light.worker.runner.common import JobContext
from qgis_server_light.worker.runner.process import ProcessRunner


class TestProcessRunnerIntegration:
    def test_execute_buffer(self, process_qgis_app, data_path, placenames_layer):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:buffer",
                inputs=[
                    ExecuteInput("INPUT", [placenames_layer]),
                    ExecuteInput("DISTANCE", [1.0]),
                    ExecuteInput("END_CAP_STYLE", ["Round"]),
                    ExecuteInput("JOIN_STYLE", ["Round"]),
                    ExecuteInput("MITER_LIMIT", [2.0]),
                    ExecuteInput("DISSOLVE", [False]),
                    ExecuteInput("SEPARATE_DISJOINT", [False]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:buffer"],
                process_output_dir=f"{data_path}/.process_output",
            ),
            job_info,
            {},
        )
        result = runner.run()
        assert isinstance(result, JobResult)
        assert result.id == job_id
        assert result.content_type == (
            "application/qgis-server-light.interface.job.process.ProcessResult"
        )
        process_result = JsonParser().from_bytes(result.data, ProcessResult)
        assert (
            ResultOutput(
                "OUTPUT",
                Reference(href=f"{job_id}/OUTPUT.geojson", type="application/geo+json"),
            )
            in process_result.outputs
        )

    def test_execute_centroids(self, process_qgis_app, data_path, placenames_layer):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [placenames_layer]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=f"{data_path}/.process_output",
            ),
            job_info,
            {},
        )
        result = runner.run()
        assert isinstance(result, JobResult)
        assert result.id == job_id
        assert result.content_type == (
            "application/qgis-server-light.interface.job.process.ProcessResult"
        )
        process_result = JsonParser().from_bytes(result.data, ProcessResult)
        assert (
            ResultOutput(
                "OUTPUT",
                Reference(href=f"{job_id}/OUTPUT.geojson", type="application/geo+json"),
            )
            in process_result.outputs
        )

    def test_execute_unknown_algorithm(self, process_qgis_app, data_path):
        job_info = QslJobInfoExecuteProcess(
            id=str(uuid.uuid4()),
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:does_not_exist",
                inputs=[],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:does_not_exist"],
                process_output_dir=f"{data_path}/.process_output",
            ),
            job_info,
            {},
        )
        with pytest.raises(RuntimeError, match="native:does_not_exist` not found"):
            runner.run()

    def test_execute_failing_algorithm(self, process_qgis_app, data_path):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [f"{data_path}/does_not_exist.gpkg"]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=f"{data_path}/.process_output",
            ),
            job_info,
            {},
        )
        with pytest.raises(RuntimeError, match="native:centroids` failed"):
            runner.run()

    def test_execute_algorithm_not_served(self, process_qgis_app, data_path):
        job_info = QslJobInfoExecuteProcess(
            id=str(uuid.uuid4()),
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(base_path=data_path, process_allowlist=["native:buffer"]),
            job_info,
            {},
        )
        with pytest.raises(RuntimeError, match="native:centroids` is not served"):
            runner.run()

    def test_execute_without_process_output_dir(self, process_qgis_app, data_path):
        job_info = QslJobInfoExecuteProcess(
            id=str(uuid.uuid4()),
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(base_path=data_path, process_allowlist=["native:centroids"]),
            job_info,
            {},
        )
        with pytest.raises(RuntimeError, match="No process output dir configured"):
            runner.run()

    def test_execute_writes_destination_into_job_dir(
        self, process_qgis_app, data_path, tmp_path, placenames_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [placenames_layer]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        runner.run()
        assert (tmp_path / job_id / "OUTPUT.geojson").is_file()

    def test_execute_file_and_literal_outputs(
        self, process_qgis_app, data_path, tmp_path, placenames_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:basicstatisticsforfields",
                inputs=[
                    ExecuteInput("INPUT_LAYER", [placenames_layer]),
                    ExecuteInput("FIELD_NAME", ["name"]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:basicstatisticsforfields"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        result = runner.run()
        process_result = JsonParser().from_bytes(result.data, ProcessResult)
        assert (
            ResultOutput(
                "OUTPUT_HTML_FILE",
                Reference(href=f"{job_id}/OUTPUT_HTML_FILE.html", type="text/html"),
            )
            in process_result.outputs
        )
        assert ResultOutput("COUNT", 93) in process_result.outputs
        assert ResultOutput("MIN", "Aarau") in process_result.outputs

    def test_execute_client_destination_rejected(
        self, process_qgis_app, data_path, tmp_path, placenames_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [placenames_layer]),
                    ExecuteInput("OUTPUT", ["/tmp/somewhere_else.gpkg"]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        with pytest.raises(ValueError, match="Destination `OUTPUT` is set by the worker"):
            runner.run()
        assert not (tmp_path / job_id).exists()

    @pytest.mark.parametrize(
        "process_id",
        [
            # file output of any extension, no format to offer
            "native:filedownloader",
            # folder output, no file at all
            "native:splitvectorlayer",
        ],
    )
    def test_execute_unknown_destination_extension(
        self, process_qgis_app, data_path, tmp_path, process_id
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id=process_id,
                inputs=[],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=[process_id],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        with pytest.raises(ValueError, match="unsupported output"):
            runner.run()
        assert not (tmp_path / job_id).exists()

    def test_execute_failing_algorithm_removes_job_dir(self, process_qgis_app, data_path, tmp_path):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [f"{data_path}/does_not_exist.gpkg"]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        with pytest.raises(RuntimeError, match="native:centroids` failed"):
            runner.run()
        assert not (tmp_path / job_id).exists()

    def test_execute_existing_job_dir_kept(self, process_qgis_app, data_path, tmp_path):
        job_id = str(uuid.uuid4())
        (tmp_path / job_id).mkdir()
        (tmp_path / job_id / "OUTPUT.gpkg").write_text("result of an earlier job")
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [f"{data_path}/does_not_exist.gpkg"]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        with pytest.raises(FileExistsError):
            runner.run()
        assert (tmp_path / job_id / "OUTPUT.gpkg").read_text() == "result of an earlier job"

    def test_execute_multiple_layers(self, process_qgis_app, data_path, tmp_path, placenames_layer):
        job_id = str(uuid.uuid4())
        # the placenames twice as the values of the one input taking multiple layers
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:mergevectorlayers",
                inputs=[
                    ExecuteInput("LAYERS", [placenames_layer, placenames_layer]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:mergevectorlayers"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        runner.run()
        # both layers were merged, 93 placenames of each
        merged = json.loads((tmp_path / job_id / "OUTPUT.geojson").read_text())
        assert len(merged["features"]) == 186

    def test_execute_map_layer_with_raster(
        self, process_qgis_app, data_path, tmp_path, geotiff_layer
    ):
        job_id = str(uuid.uuid4())
        # the input is a map layer, it takes a raster as well as a vector layer
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:polygonfromlayerextent",
                inputs=[
                    ExecuteInput("INPUT", [geotiff_layer]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:polygonfromlayerextent"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        runner.run()
        # the extent of the raster is the one polygon of the output
        extent = json.loads((tmp_path / job_id / "OUTPUT.geojson").read_text())
        assert len(extent["features"]) == 1
        assert extent["features"][0]["geometry"]["type"] == "Polygon"

    def test_execute_multiple_layers_of_both_kinds(
        self, process_qgis_app, data_path, tmp_path, placenames_layer, geotiff_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:exportlayersinformation",
                inputs=[
                    ExecuteInput("LAYERS", [placenames_layer, geotiff_layer]),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:exportlayersinformation"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        runner.run()
        # one feature per layer, the vector and the raster one
        information = json.loads((tmp_path / job_id / "OUTPUT.geojson").read_text())
        assert len(information["features"]) == 2

    @pytest.mark.parametrize(
        "distance",
        [
            # no value at all
            [],
            # two values for a parameter taking only one
            [1.0, 2.0],
        ],
    )
    def test_execute_single_value_parameter_takes_exactly_one(
        self, process_qgis_app, data_path, tmp_path, placenames_layer, distance
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:buffer",
                inputs=[
                    ExecuteInput("INPUT", [placenames_layer]),
                    ExecuteInput("DISTANCE", distance),
                ],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:buffer"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        with pytest.raises(ValueError, match="Parameter `DISTANCE` takes exactly one value"):
            runner.run()
        # the values are checked before the job dir is created
        assert not (tmp_path / job_id).exists()

    def test_execute_internal_process(
        self, process_qgis_app, data_path, tmp_path, placenames_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[
                    ExecuteInput("INPUT", [placenames_layer]),
                ],
            ),
        )

        # the algorithm is only on the internal allowlist, it is served all the same
        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_internal_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        runner.run()
        assert (tmp_path / job_id / "OUTPUT.geojson").is_file()

    def test_execute_algorithm_requiring_project(self, process_qgis_app, data_path, tmp_path):
        job_info = QslJobInfoExecuteProcess(
            id=str(uuid.uuid4()),
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:atlaslayouttopdf",
                inputs=[],
            ),
        )

        # even on the allowlist, the runner has no project to give to the algorithm
        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:atlaslayouttopdf"],
                process_output_dir=tmp_path,
            ),
            job_info,
            {},
        )
        with pytest.raises(RuntimeError, match="native:atlaslayouttopdf` requires a project"):
            runner.run()

    def test_execute_reports_progress(
        self, process_qgis_app, data_path, tmp_path, placenames_layer, geotiff_layer
    ):
        job_info = QslJobInfoExecuteProcess(
            id=str(uuid.uuid4()),
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:exportlayersinformation",
                inputs=[
                    ExecuteInput("LAYERS", [placenames_layer, geotiff_layer]),
                ],
            ),
        )

        # we listen to the progress the way the engine does, through the feedback in the
        # context
        reported_progress = []
        feedback = QgsProcessingFeedback()
        feedback.progressChanged.connect(reported_progress.append)
        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:exportlayersinformation"],
                process_output_dir=tmp_path,
                feedback=feedback,
            ),
            job_info,
            {},
        )
        runner.run()
        # the algorithm reports once per layer, half way and done
        assert reported_progress == [50.0, 100.0]

    def test_execute_canceled_job_removes_job_dir(
        self, process_qgis_app, data_path, tmp_path, placenames_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[ExecuteInput("INPUT", [placenames_layer])],
            ),
        )
        # the guard of the worker canceled the job before the algorithm got far, it
        # stops its loop and still answers ok with what it has so far
        feedback = QgsProcessingFeedback()
        feedback.cancel()

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
                feedback=feedback,
            ),
            job_info,
            {},
        )
        # a partial output is no result, the job fails and leaves no files behind
        with pytest.raises(RuntimeError, match="native:centroids` was canceled"):
            runner.run()
        assert not (tmp_path / job_id).exists()

    def test_execute_layer_with_too_many_features_refused(
        self, process_qgis_app, data_path, tmp_path, placenames_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[ExecuteInput("INPUT", [placenames_layer])],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
                # the placenames have 93 features, one too many
                process_max_features=92,
            ),
            job_info,
            {},
        )
        # refused before the algorithm runs, so nothing is written
        with pytest.raises(ValueError, match="`test-local-gpkg` has more than 92 features"):
            runner.run()
        assert not (tmp_path / job_id).exists()

    @pytest.mark.parametrize(
        "process_max_features",
        [
            # the placenames have exactly as many features as allowed
            93,
            # no limit configured
            None,
        ],
    )
    def test_execute_layer_within_max_features(
        self, process_qgis_app, data_path, tmp_path, placenames_layer, process_max_features
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:centroids",
                inputs=[ExecuteInput("INPUT", [placenames_layer])],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:centroids"],
                process_output_dir=tmp_path,
                process_max_features=process_max_features,
            ),
            job_info,
            {},
        )
        runner.run()
        centroids = json.loads((tmp_path / job_id / "OUTPUT.geojson").read_text())
        assert len(centroids["features"]) == 93

    def test_execute_raster_has_no_feature_limit(
        self, process_qgis_app, data_path, tmp_path, geotiff_layer
    ):
        job_id = str(uuid.uuid4())
        job_info = QslJobInfoExecuteProcess(
            id=job_id,
            type=QslJobInfoExecuteProcess.__name__,
            job=QslJobParameterExecuteProcess(
                process_id="native:polygonfromlayerextent",
                inputs=[ExecuteInput("INPUT", [geotiff_layer])],
            ),
        )

        runner = ProcessRunner(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:polygonfromlayerextent"],
                process_output_dir=tmp_path,
                # a raster has pixels and no features, the limit doesn't apply to it
                process_max_features=1,
            ),
            job_info,
            {},
        )
        runner.run()
        assert (tmp_path / job_id / "OUTPUT.geojson").exists()


class TestProcessRunnerPrepare:
    def test_prepare_adds_native_algorithms_once(self, process_qgis_app):
        # the fixture prepared the shared application already, a second engine booting
        # the process runner prepares it again
        ProcessRunner.prepare(process_qgis_app)

        registry = process_qgis_app.processingRegistry()
        # the native algorithms are there and their provider only once
        assert registry.algorithmById("native:buffer") is not None
        assert [provider.id() for provider in registry.providers()].count("native") == 1


class TestProcessRunnerInfo:
    @pytest.mark.parametrize(
        "process_allowlist",
        [
            ["native:centroids"],
            ["native:buffer", "native:centroids"],
        ],
    )
    def test_info_follows_allowlist(self, process_qgis_app, data_path, process_allowlist):
        process_descriptions = ProcessRunner.info(
            process_qgis_app, JobContext(base_path=data_path, process_allowlist=process_allowlist)
        )
        assert [process.id for process in process_descriptions.processes] == process_allowlist

    def test_info_skips_algorithms_it_cant_serve(self, process_qgis_app, data_path, caplog):
        process_descriptions = ProcessRunner.info(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=[
                    "native:centroids",
                    # has an expression parameter, there is no mapping for it
                    "native:extractbyexpression",
                    # requires a project, the runner has none
                    "native:atlaslayouttopdf",
                ],
            ),
        )
        # only the one it can serve is described, the others are skipped and not fatal
        assert [process.id for process in process_descriptions.processes] == ["native:centroids"]
        assert (
            "Algorithm `native:extractbyexpression` of the allowlist skipped: "
            "unsupported parameter: EXPRESSION, QgsProcessingParameterExpression"
        ) in caplog.messages
        assert (
            "Algorithm `native:atlaslayouttopdf` of the allowlist skipped: requires a project"
        ) in caplog.messages

    def test_info_marks_internal_processes(self, process_qgis_app, data_path):
        process_descriptions = ProcessRunner.info(
            process_qgis_app,
            JobContext(
                base_path=data_path,
                process_allowlist=["native:buffer"],
                process_internal_allowlist=["native:centroids"],
            ),
        )
        # both are described, only the internal one is marked, the consumer must not
        # publish it
        assert [(process.id, process.internal) for process in process_descriptions.processes] == [
            ("native:buffer", None),
            ("native:centroids", True),
        ]

    def test_info_unknown_algorithm(self, process_qgis_app, data_path):
        with pytest.raises(LookupError, match="native:does_not_exist` of the allowlist"):
            ProcessRunner.info(
                process_qgis_app,
                JobContext(base_path=data_path, process_allowlist=["native:does_not_exist"]),
            )
