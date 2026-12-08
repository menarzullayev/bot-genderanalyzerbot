"""GeminiClient against a local aiohttp server: wire format, key placement, errors, timeout.

No network: the real API is never called from tests.
"""

import asyncio

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from gender_analyzer.modules.analysis.infrastructure.gemini_client import GeminiClient, GeminiError

MODEL = "gemini-3.1-flash-lite-preview"
PROMPT = "Analyze these users"
KEY = "k-test-not-real"
ANSWER = {"candidates": [{"content": {"role": "model", "parts": [{"text": '{"1": "Male"}'}]}}]}


async def _server(handler) -> TestServer:
    app = web.Application()
    app.router.add_route("POST", "/{tail:.*}", handler)
    return TestServer(app)


def _base(server: TestServer) -> str:
    return str(server.make_url("")).rstrip("/")


async def test_returns_first_candidate_text_and_sends_the_key_in_a_header_only():
    seen = {}

    async def handler(request: web.Request) -> web.Response:
        seen["path"] = request.path
        seen["query"] = request.query_string
        seen["key"] = request.headers.get("x-goog-api-key")
        seen["body"] = await request.json()
        return web.json_response(ANSWER)

    async with await _server(handler) as server:
        text = await GeminiClient(KEY, base_url=_base(server)).generate_json(MODEL, PROMPT)

    assert text == '{"1": "Male"}'
    assert seen["path"] == f"/v1beta/models/{MODEL}:generateContent"
    assert seen["query"] == ""
    assert seen["key"] == KEY
    assert seen["body"]["contents"] == [{"role": "user", "parts": [{"text": PROMPT}]}]
    assert seen["body"]["generationConfig"] == {"responseMimeType": "application/json"}


async def test_http_error_keeps_status_and_message_without_the_key():
    async def handler(request: web.Request) -> web.Response:
        return web.json_response({"error": {"message": "quota exceeded"}}, status=503)

    async with await _server(handler) as server:
        with pytest.raises(GeminiError) as exc:
            await GeminiClient(KEY, base_url=_base(server)).generate_json(MODEL, PROMPT)

    assert exc.value.status == 503
    assert "503" in str(exc.value)
    assert "quota exceeded" in str(exc.value)
    assert KEY not in str(exc.value)


async def test_non_json_error_body_is_reported_with_its_status():
    async def handler(request: web.Request) -> web.Response:
        return web.Response(text="<html>bad gateway</html>", status=502)

    async with await _server(handler) as server:
        with pytest.raises(GeminiError) as exc:
            await GeminiClient(KEY, base_url=_base(server)).generate_json(MODEL, PROMPT)

    assert exc.value.status == 502


@pytest.mark.parametrize(
    "payload",
    [
        {"promptFeedback": {"blockReason": "SAFETY"}},
        {"candidates": [{"content": {"parts": [{}]}}]},
    ],
)
async def test_answer_without_text_is_an_error(payload):
    async def handler(request: web.Request) -> web.Response:
        return web.json_response(payload)

    async with await _server(handler) as server:
        with pytest.raises(GeminiError) as exc:
            await GeminiClient(KEY, base_url=_base(server)).generate_json(MODEL, PROMPT)

    assert exc.value.status is None


async def test_slow_server_hits_the_timeout():
    async def handler(request: web.Request) -> web.Response:
        await asyncio.sleep(1)
        return web.json_response(ANSWER)

    async with await _server(handler) as server:
        client = GeminiClient(KEY, base_url=_base(server), timeout=0.1)
        with pytest.raises(GeminiError, match="timed out"):
            await client.generate_json(MODEL, PROMPT)


async def test_missing_key_fails_before_any_request():
    with pytest.raises(GeminiError, match="GEMINI_API_KEY"):
        await GeminiClient("", base_url="http://127.0.0.1:9").generate_json(MODEL, PROMPT)
