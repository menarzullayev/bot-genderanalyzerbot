"""The WSGI log context must survive an error: the framework logs it after the wrapper returned.

Decision 0008.76, the same rule as docs/standards/logging.
"""

from collections.abc import Callable
from typing import Any

import pytest
import structlog
from gender_analyzer.infrastructure.observability.context_wsgi import WSGIRequestLogContext


def _start_response(
    status: str, headers: list[tuple[str, str]], exc_info: Any = None
) -> Callable[[bytes], object]:
    return lambda _body: None


def test_wsgi_error_keeps_the_request_context() -> None:
    structlog.contextvars.clear_contextvars()

    def app(environ: dict[str, Any], start_response: Any) -> list[bytes]:
        raise ValueError("boom")

    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/x", "HTTP_X_REQUEST_ID": "r1"}
    with pytest.raises(ValueError, match="boom"):
        WSGIRequestLogContext(app)(environ, _start_response)
    assert structlog.contextvars.get_contextvars()["request_id"] == "r1"
    structlog.contextvars.clear_contextvars()
