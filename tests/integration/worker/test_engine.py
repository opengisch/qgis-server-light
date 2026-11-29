import uuid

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

    def __init__(self, qgis, context: EngineContext):
        self.qgis = qgis
        self.context = context
        self.layer_cache = LayerCache()
        self.available_runner_classes_by_job_info = {
            "QslJobInfoExecuteProcess": ProcessRunner,
        }

    def __del__(self):
        pass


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
        engine.process(job_info, reported_progress.append)
        # the runner reported through the progress the engine handed over
        assert reported_progress == [50.0, 100.0]
        # but only in its own copy of the context, the next job of the engine starts
        # without anybody listening
        assert engine.context.progress is None
