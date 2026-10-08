"""House contract tests; every HTTP request is mocked and no model is called."""

import io
from http.client import IncompleteRead
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler

from agenthon_agent import house
from agenthon_agent.house import HouseClient, HouseError


ENV = {
    "MODEL_ENDPOINT": "http://house.example:8080",
    "MODEL_NAME": "injected-house-alias",
    "MODEL_TOKEN": "test-only-bearer",
}
MESSAGES = [{"role": "user", "content": "Write a Python solution: π."}]


class Response(io.BytesIO):
    status = 200


def response_for(content="print('ok')", *, finish_reason="stop", **message_fields):
    return Response(json.dumps({"choices": [{
        "finish_reason": finish_reason,
        "message": {"role": "assistant", "content": content, **message_fields},
    }]}).encode("utf-8"))


class HouseClientTests(unittest.TestCase):
    def setUp(self):
        # Windows OpenSSL may need these OS paths on first initialization.
        operating_system_env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
        self.environment = patch.dict(os.environ, {**operating_system_env, **ENV}, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_exact_house_request_and_fixed_sampling(self):
        client = HouseClient.from_env()
        with patch.object(house, "urlopen", return_value=response_for()) as open_mock:
            self.assertEqual(client.complete(MESSAGES, timeout_seconds=9.5), "print('ok')")
        request = open_mock.call_args.args[0]
        self.assertEqual(request.full_url, ENV["MODEL_ENDPOINT"] + "/v1/chat/completions")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer " + ENV["MODEL_TOKEN"])
        self.assertEqual(request.get_header("Content-type"), "application/json")
        self.assertEqual(open_mock.call_args.kwargs, {"timeout": 9.5})
        self.assertEqual(json.loads(request.data), {
            "model": ENV["MODEL_NAME"], "messages": MESSAGES,
            "max_tokens": 4000, "n": 1, "temperature": 0, "seed": 42,
            "chat_template_kwargs": {"enable_thinking": False},
        })
        self.assertEqual(client.requests_used, 1)

    def test_trailing_origin_slash_does_not_duplicate_api_separator(self):
        os.environ["MODEL_ENDPOINT"] += "/"
        with patch.object(house, "urlopen", return_value=response_for()) as open_mock:
            HouseClient.from_env(max_tokens=1200).complete(MESSAGES)
        request = open_mock.call_args.args[0]
        self.assertEqual(request.full_url, "http://house.example:8080/v1/chat/completions")
        self.assertEqual(json.loads(request.data)["max_tokens"], 1200)

    def test_missing_env_fails_without_fallback_or_secret_in_error(self):
        for missing in ENV:
            with self.subTest(missing=missing), patch.dict(os.environ, ENV, clear=True):
                del os.environ[missing]
                with self.assertRaises(HouseError) as caught:
                    HouseClient.from_env()
                self.assertIn(missing, str(caught.exception))
                self.assertNotIn(ENV["MODEL_TOKEN"], str(caught.exception))

    def test_invalid_origins_are_rejected(self):
        for endpoint in (
            "https://house.example/v1", "https://house.example//", "https://house.example?x=1",
            "https://house.example#fragment", "https://house.example?", "https://user:secret@house.example",
            "file:///house", "//house.example", "https://", "https://house.example:70000",
            "https://house.example:", "https://house.example:abc", "https://[broken",
            " https://house.example", "https://house.example\n", "https://house.example\\other",
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(HouseError):
                HouseClient(endpoint, ENV["MODEL_NAME"], ENV["MODEL_TOKEN"])

    def test_budgets_enforce_organizer_limits(self):
        for key, bad_values in {"max_requests": (0, 26, True, 1.5), "max_tokens": (0, 4001, False, 10.5)}.items():
            for value in bad_values:
                with self.subTest(key=key, value=value), self.assertRaises(HouseError):
                    HouseClient.from_env(**{key: value})
        HouseClient.from_env(max_requests=25, max_tokens=4000)

    def test_request_cap_blocks_next_call_before_network(self):
        client = HouseClient.from_env(max_requests=2)
        with patch.object(house, "urlopen", side_effect=lambda *args, **kwargs: response_for()) as open_mock:
            client.complete(MESSAGES)
            client.complete(MESSAGES)
            with self.assertRaisesRegex(HouseError, "budget exhausted"):
                client.complete(MESSAGES)
        self.assertEqual(open_mock.call_count, 2)
        self.assertEqual(client.requests_used, 2)

    def test_failed_network_spends_slot_without_retry_or_sensitive_error(self):
        client = HouseClient.from_env(max_requests=1)
        unsafe_error = URLError("proxy-login-secret " + ENV["MODEL_TOKEN"] + " " + ENV["MODEL_ENDPOINT"])
        with patch.object(house, "urlopen", side_effect=unsafe_error) as open_mock:
            with self.assertRaises(HouseError) as caught:
                client.complete(MESSAGES)
            with self.assertRaisesRegex(HouseError, "budget exhausted"):
                client.complete(MESSAGES)
        self.assertEqual(open_mock.call_count, 1)
        self.assertEqual(client.requests_used, 1)
        self.assertNotIn("proxy-login-secret", str(caught.exception))
        self.assertNotIn(ENV["MODEL_TOKEN"], str(caught.exception))
        self.assertNotIn(ENV["MODEL_ENDPOINT"], str(caught.exception))

    def test_http_failures_spend_slot_and_do_not_expose_response_body(self):
        for status in (302, 401, 403, 429, 500):
            with self.subTest(status=status):
                client = HouseClient.from_env()
                error = HTTPError(ENV["MODEL_ENDPOINT"], status, "unsafe-secret", {}, io.BytesIO(b"unsafe-body"))
                with patch.object(house, "urlopen", side_effect=error) as open_mock:
                    with self.assertRaises(HouseError) as caught:
                        client.complete(MESSAGES)
                self.assertIn(str(status), str(caught.exception))
                self.assertNotIn("unsafe", str(caught.exception))
                self.assertEqual(client.requests_used, 1)
                self.assertEqual(open_mock.call_count, 1)

    def test_lost_http_response_is_safe_and_spends_slot(self):
        client = HouseClient.from_env()
        with patch.object(house, "urlopen", side_effect=IncompleteRead(b"unsafe-partial-body")):
            with self.assertRaisesRegex(HouseError, "connection failed") as caught:
                client.complete(MESSAGES)
        self.assertNotIn("unsafe-partial-body", str(caught.exception))
        self.assertEqual(client.requests_used, 1)

    def test_invalid_messages_and_timeouts_spend_no_requests(self):
        client = HouseClient.from_env()
        for messages in ([], "text", [{}], [{"role": "tool", "content": "x"}], [{"role": [], "content": "x"}],
                         [{"role": "user", "content": []}],
                         [{"role": "user", "content": "x", "tool_calls": []}]):
            with self.subTest(messages=messages), self.assertRaises(HouseError):
                client.complete(messages)
        for timeout in (0, -1, float("inf"), float("nan"), True, "60"):
            with self.subTest(timeout=timeout), self.assertRaises(HouseError):
                client.complete(MESSAGES, timeout_seconds=timeout)
        self.assertEqual(client.requests_used, 0)

    def test_truncated_empty_and_tool_answers_are_rejected(self):
        cases = (
            {"finish_reason": "length"}, {"finish_reason": "content_filter"}, {"finish_reason": None},
            {"content": "  "}, {"content": None}, {"content": []},
            {"tool_calls": [{"function": {"name": "exec"}}]}, {"refusal": "cannot answer"},
        )
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                client = HouseClient.from_env()
                with patch.object(house, "urlopen", return_value=response_for(**kwargs)):
                    with self.assertRaises(HouseError):
                        client.complete(MESSAGES)
                self.assertEqual(client.requests_used, 1)

    def test_malformed_response_is_rejected_without_returning_body(self):
        for body in (b"unsafe-body", b"\xff", b"[]", b"{}", b'{"choices":[]}',
                     b'{"error":{"message":"unsafe-body"}}', b'{"choices":[null]}'):
            with self.subTest(body=body), patch.object(house, "urlopen", return_value=Response(body)):
                with self.assertRaises(HouseError) as caught:
                    HouseClient.from_env().complete(MESSAGES)
                self.assertNotIn("unsafe-body", str(caught.exception))

    def test_response_body_size_is_bounded(self):
        with patch.object(house, "urlopen", return_value=Response(b"x" * (house.MAX_RESPONSE_BYTES + 1))):
            with self.assertRaisesRegex(HouseError, "safety limit"):
                HouseClient.from_env().complete(MESSAGES)

    def test_proxy_environment_is_preserved_and_default_proxy_handler_exists(self):
        proxies = {"http_proxy": "http://login:password@proxy.example:3128",
                   "https_proxy": "http://login:password@proxy.example:3128", "NO_PROXY": "localhost"}
        with patch.dict(os.environ, proxies):
            environment_before = dict(os.environ)
            opener = house.build_opener(house._NoRedirect())
            handler = next(handler for handler in opener.handlers if isinstance(handler, ProxyHandler))
            self.assertEqual(handler.proxies["http"], proxies["http_proxy"])
            self.assertEqual(handler.proxies["https"], proxies["https_proxy"])
            with patch.object(house, "urlopen", return_value=response_for()):
                HouseClient.from_env().complete(MESSAGES)
            self.assertEqual(dict(os.environ), environment_before)

    def test_transport_keeps_default_handlers_and_disables_redirects(self):
        request = house.Request("http://house.example:8080/v1/chat/completions", method="POST")
        with patch.object(house, "build_opener") as build_mock:
            house.urlopen(request, timeout=1.0)
        self.assertIsInstance(build_mock.call_args.args[0], house._NoRedirect)
        build_mock.return_value.open.assert_called_once_with(request, timeout=1.0)
        self.assertIsNone(house._NoRedirect().redirect_request(request, None, 302, "redirect", {}, "http://elsewhere"))


if __name__ == "__main__":
    unittest.main()
