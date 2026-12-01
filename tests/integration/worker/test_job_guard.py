import logging
import time

import pytest
from qgis.core import QgsProcessingFeedback

from qgis_server_light.worker import job_guard
from qgis_server_light.worker.job_guard import (
    JobDismissedError,
    JobGuard,
    JobLimitExceededError,
)


@pytest.fixture
def fast_guard(monkeypatch):
    # the guard looks every second in a worker, the tests don't want to wait for it
    monkeypatch.setattr(JobGuard, "check_interval", 0.01)


@pytest.mark.usefixtures("qgis_app", "fast_guard")
class TestJobGuard:
    def test_dismissed_job_is_canceled(self):
        guard = JobGuard(
            QgsProcessingFeedback(),
            # somebody dismissed the job, the cancel flag is in its hash
            dismissed=lambda: True,
            abandon=lambda reason: pytest.fail("a job which stops is not abandoned"),
        )
        with pytest.raises(JobDismissedError, match="The job was dismissed."), guard as feedback:
            # the algorithm checks its feedback while it works, like QGIS algorithms
            # do, and stops with an error once it is canceled
            for _ in range(500):
                if feedback.isCanceled():
                    break
                time.sleep(0.01)
            raise RuntimeError("Algorithm `native:buffer` was canceled")

    def test_job_running_too_long_is_canceled(self):
        guard = JobGuard(
            QgsProcessingFeedback(),
            dismissed=lambda: False,
            abandon=lambda reason: pytest.fail("a job which stops is not abandoned"),
            # the job may run for 50 milliseconds
            timeout=0.05,
        )
        with (
            pytest.raises(JobLimitExceededError, match="ran longer than 0.05 seconds"),
            guard as feedback,
        ):
            for _ in range(500):
                if feedback.isCanceled():
                    break
                time.sleep(0.01)
            raise RuntimeError("Algorithm `native:buffer` was canceled")

    def test_job_writing_too_much_is_canceled(self, tmp_path):
        guard = JobGuard(
            QgsProcessingFeedback(),
            dismissed=lambda: False,
            abandon=lambda reason: pytest.fail("a job which stops is not abandoned"),
            output_dir=tmp_path,
            # the job may write 10 bytes
            max_output_size=10,
        )
        with pytest.raises(JobLimitExceededError, match="grew beyond 10 bytes"), guard as feedback:
            # the algorithm writes its output file in a sub dir, which counts as well
            (tmp_path / "OUTPUT").mkdir()
            (tmp_path / "OUTPUT" / "OUTPUT.geojson").write_text('{"type": "FeatureCollection"}')
            for _ in range(500):
                if feedback.isCanceled():
                    break
                time.sleep(0.01)
            raise RuntimeError("Algorithm `native:buffer` was canceled")

    def test_job_within_its_limits_is_left_alone(self, tmp_path):
        guard = JobGuard(
            QgsProcessingFeedback(),
            dismissed=lambda: False,
            abandon=lambda reason: pytest.fail("a job which stops is not abandoned"),
            timeout=60,
            output_dir=tmp_path,
            max_output_size=1000,
        )
        with guard as feedback:
            (tmp_path / "OUTPUT.geojson").write_text('{"type": "FeatureCollection"}')
            # the guard looks at the job a couple of times meanwhile
            time.sleep(0.1)
        assert not feedback.isCanceled()

    def test_job_finishing_before_it_noticed_the_cancel_keeps_its_result(self):
        guard = JobGuard(
            QgsProcessingFeedback(),
            dismissed=lambda: True,
            abandon=lambda reason: pytest.fail("a finished job is not abandoned"),
        )
        # the job is done before it looks at its feedback again, nothing is raised: the
        # result is there, the worker delivers it
        with guard as feedback:
            for _ in range(500):
                if feedback.isCanceled():
                    break
                time.sleep(0.01)
        assert guard.reason is not None

    def test_redis_hiccup_does_not_cancel_the_job(self, caplog):
        def dismissed():
            # redis is gone for a moment, the guard can't ask for the cancel flag
            raise ConnectionError("Connection refused.")

        guard = JobGuard(
            QgsProcessingFeedback(),
            dismissed=dismissed,
            abandon=lambda reason: pytest.fail("a job which stops is not abandoned"),
        )
        with caplog.at_level(logging.WARNING), guard as feedback:
            time.sleep(0.05)
        # the job went on, the guard only told about it and asked again later
        assert not feedback.isCanceled()
        assert "Could not check if the job was dismissed: Connection refused." in caplog.text

    def test_job_ignoring_the_cancel_is_abandoned_and_the_worker_exits(self, monkeypatch):
        # leaving the process would end the test run, so the exit is only noted
        exit_codes = []
        monkeypatch.setattr(job_guard.os, "_exit", exit_codes.append)
        monkeypatch.setattr(JobGuard, "cancel_grace", 0.05)
        abandoned = []
        guard = JobGuard(
            QgsProcessingFeedback(),
            dismissed=lambda: True,
            abandon=abandoned.append,
        )
        with guard:
            # native code which never looks at its feedback, it is still busy when the
            # grace is over
            for _ in range(500):
                if exit_codes:
                    break
                time.sleep(0.01)
        # the job was finished for good with the reason before the worker left
        assert [str(reason) for reason in abandoned] == ["The job was dismissed."]
        assert exit_codes == [1]
