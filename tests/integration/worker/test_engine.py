import uuid

from qgis.core import QgsProcessingFeedback

from qgis_server_light.interface.job.process.input import (
    ExecuteInput,
    QslJobInfoExecuteProcess,
    QslJobParameterExecuteProcess,
)
from qgis_server_light.worker.engine import Engine, EngineContext
from qgis_server_light.worker.layer_cache import LayerCache
from qgis_server_light.worker.runner.process import ProcessRunner


class EngineWithSharedQgis(Engine):
    """Takes the QGIS application of the test session instead of booting its own, QGIS
    can't be created twice in one process."""

    def __init__(self, qgis, context: EngineContext, runner_plugins: list[str]):
        self.qgis = qgis
        self.context = context
        self.layer_cache = LayerCache()
        self.available_runner_classes = {}
        self.available_runner_classes_by_job_info = {}
        self.available_job_info_classes = {}
        # loaded like on boot, so the runners are prepared by the engine itself
        self._load_runner_plugins(runner_plugins)

    def __del__(self):
        pass


class TestEngineBoot:
    def test_runners_are_prepared_on_boot(self, qgis_app, data_path, monkeypatch):
        # we only want to know whom the engine prepares, not what QGIS does then
        prepared = []
        monkeypatch.setattr(
            ProcessRunner, "prepare", classmethod(lambda cls, qgis: prepared.append(qgis))
        )

        EngineWithSharedQgis(
            qgis_app,
            EngineContext(base_path=data_path),
            ["qgis_server_light.worker.runner.process.ProcessRunner"],
        )

        # the process runner was prepared once, with the application of the engine
        assert prepared == [qgis_app]


class TestEngineProcess:
    def test_progress_goes_to_the_job_only(
        self, qgis_app, data_path, tmp_path, placenames_layer, geotiff_layer
    ):
        engine = EngineWithSharedQgis(
            qgis_app,
            EngineContext(
                base_path=data_path,
                process_allowlist=["native:exportlayersinformation"],
                process_output_dir=tmp_path,
            ),
            # a process-worker boots with the process runner only
            ["qgis_server_light.worker.runner.process.ProcessRunner"],
        )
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

        reported_progress = []
        feedback = QgsProcessingFeedback()
        feedback.progressChanged.connect(reported_progress.append)
        engine.process(job_info, feedback)
        # the runner reported through the feedback the engine handed over
        assert reported_progress == [50.0, 100.0]
        # but only in its own copy of the context, the next job of the engine starts
        # without anybody listening
        assert engine.context.feedback is None
