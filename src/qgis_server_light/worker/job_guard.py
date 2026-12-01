import logging
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path

from qgis.core import QgsProcessingFeedback


class JobDismissedError(Exception):
    """The job was dismissed while it ran."""


class JobLimitExceededError(Exception):
    """The job ran too long or wrote too much."""


class JobGuard:
    """Watches a running process job from its own thread, the algorithm blocks the
    thread of the worker. Once the job is dismissed, runs longer than `timeout` or its
    outputs grow beyond `max_output_size`, the guard cancels the feedback of the job.
    QGIS algorithms check it and stop. Native code which doesn't check it would keep the
    worker busy forever, so if the job doesn't stop within `cancel_grace` the guard
    abandons it and ends the worker process the hard way, its restart brings it back.

    Used as context manager around the job, it hands out the feedback the job runs with
    and turns the error of a job it canceled into the reason it canceled it.

    Attributes:
        check_interval: Seconds between two looks at the job.
        cancel_grace: Seconds a canceled job has to stop before the worker exits.
    """

    check_interval: float = 1.0
    cancel_grace: float = 30.0

    def __init__(
        self,
        feedback: QgsProcessingFeedback,
        dismissed: Callable[[], bool],
        abandon: Callable[[Exception], None],
        timeout: float | None = None,
        output_dir: Path | None = None,
        max_output_size: int | None = None,
    ):
        """
        Args:
            feedback: The feedback the job runs with.
            dismissed: Tells if somebody dismissed the job.
            abandon: Finishes the job for good before the worker exits, it gets the
                reason the job was canceled for.
            timeout: Seconds the job may run, `None` for no limit.
            output_dir: The dir the job writes its outputs to.
            max_output_size: Bytes the job may write into `output_dir`, `None` for no
                limit.
        """
        self.feedback = feedback
        self.dismissed = dismissed
        self.abandon = abandon
        self.timeout = timeout
        self.output_dir = output_dir
        self.max_output_size = max_output_size
        self.reason: Exception | None = None
        self.finished = threading.Event()
        self.thread = threading.Thread(target=self.watch, name="job-guard", daemon=True)

    def __enter__(self) -> QgsProcessingFeedback:
        """Starts the clock of the timeout and the watch.

        Returns:
            The feedback the job has to run with, it is the line the guard pulls on.
        """
        self.started = time.monotonic()
        self.thread.start()
        return self.feedback

    def __exit__(self, exc_type, exc, traceback):
        """Stops the watch once the job is over, however it ended. The error of a job the
        guard canceled tells little more than "canceled", so it is replaced by the reason,
        the original stays attached as cause.

        Raises:
            JobDismissedError: If the guard canceled the job because it was dismissed.
            JobLimitExceededError: If the guard canceled the job because of a limit.
        """
        self.finished.set()
        self.thread.join()
        # a job which finished before it noticed the cancel keeps its result
        if exc is not None and self.reason is not None:
            raise self.reason from exc
        return False

    def watch(self):
        """The loop of the guard thread: it looks at the job every `check_interval`
        seconds until the job is over or there is a reason to cancel it. After the cancel
        it gives the job `cancel_grace` seconds to stop, a job ignoring it is abandoned
        together with the worker process.
        """
        while (reason := self.check()) is None:
            if self.finished.wait(self.check_interval):
                return
        self.reason = reason
        logging.warning(f"Canceling the job: {reason}")
        self.feedback.cancel()
        if self.finished.wait(self.cancel_grace):
            return
        logging.error(
            f"The job did not stop {self.cancel_grace} seconds after it was canceled, "
            "the worker exits"
        )
        self.abandon(reason)
        logging.shutdown()
        # the algorithm holds the main thread, only leaving the process stops it
        os._exit(1)

    def check(self) -> Exception | None:
        """Looks at the job once.

        Returns:
            The reason to cancel the job, `None` if it may go on.
        """
        try:
            if self.dismissed():
                return JobDismissedError("The job was dismissed.")
        except Exception as e:
            # a hiccup of redis must not end the guard, the next look asks again
            logging.warning(f"Could not check if the job was dismissed: {e}")
        if self.timeout and time.monotonic() - self.started > self.timeout:
            return JobLimitExceededError(f"The job ran longer than {self.timeout} seconds.")
        if self.max_output_size and self.output_size() > self.max_output_size:
            return JobLimitExceededError(
                f"The outputs of the job grew beyond {self.max_output_size} bytes."
            )
        return None

    def output_size(self) -> int:
        """The bytes the job has written so far."""
        if self.output_dir is None or not self.output_dir.is_dir():
            return 0
        size = 0
        for path in self.output_dir.rglob("*"):
            # the algorithm may remove a temporary file while we count
            try:
                if path.is_file():
                    size += path.stat().st_size
            except OSError:
                continue
        return size
