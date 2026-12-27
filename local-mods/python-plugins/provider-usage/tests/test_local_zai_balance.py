"""LOCAL PATCH regression tests (restored 2026-12-15): Z.AI prepaid balance.

The pay-as-you-go account has no coding-plan windows; its card is the balance
from the bigmodel console. These tests pin the fallback, the shape guards and
the credential alias order so a plugin update that drops the patch fails loud.
All HTTP is faked in-process; no request leaves, no real credential is read.
"""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load_api():
    spec = importlib.util.spec_from_file_location(
        "provider_usage_api_local_zai", ROOT / "dashboard" / "plugin_api.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["provider_usage_api_local_zai"] = mod
    spec.loader.exec_module(mod)
    return mod


API = load_api()

QUOTA_URL = "https://api.z.ai/api/monitor/usage/quota/limit"
BALANCE_PATH = "/api/biz/account/query-customer-account-report"
KEY = "SENTINEL-ZAI-USAGE-KEY"


def balance_body(available=12.34, frozen=0.0):
    return {
        "success": True,
        "data": {
            "availableBalance": available,
            "rechargeAmount": 100.0,
            "totalSpendAmount": 87.66,
            "frozenBalance": frozen,
        },
    }


class ZaiBalanceTest(unittest.TestCase):
    def setUp(self):
        self.secret_patch = mock.patch.object(
            API, "_secret", side_effect=lambda *names: KEY if "ZAI_USAGE_KEY" in names else None
        )
        self.secret_patch.start()
        self.addCleanup(self.secret_patch.stop)

    def fake_http(self, quota=None, quota_exc=None, cn=None, intl=None):
        def http(url, headers=None, **kw):
            if url == QUOTA_URL:
                if quota_exc is not None:
                    raise quota_exc
                return quota
            if url.endswith(BALANCE_PATH):
                body = cn if url.startswith("https://open.bigmodel.cn") else intl
                if isinstance(body, Exception):
                    raise body
                if body is None:
                    raise API._ProviderError("401")
                return body
            raise AssertionError("unexpected url " + url)

        return mock.patch.object(API, "_http_json", side_effect=http)

    def test_balance_only_account_shows_cny(self):
        with self.fake_http(quota_exc=API._ProviderError("no coding plan"), cn=balance_body()):
            result = API.fetch_zai()
        self.assertEqual(result["status"], "ok")
        self.assertNotIn("windows", result)
        self.assertEqual(
            result["money"], [{"label": "Balance", "left": 12.34, "cur": "CNY"}]
        )

    def test_frozen_balance_gets_its_own_row(self):
        with self.fake_http(quota_exc=API._ProviderError("no coding plan"), cn=balance_body(frozen=5.0)):
            result = API.fetch_zai()
        self.assertEqual(len(result["money"]), 2)
        self.assertEqual(result["money"][1], {"label": "Frozen", "left": 5.0, "cur": "CNY"})

    def test_windows_and_balance_coexist(self):
        quota = {
            "code": 200,
            "success": True,
            "data": {"limits": [{"type": "TOKENS_LIMIT", "percentage": 40}]},
        }
        with self.fake_http(quota=quota, cn=balance_body()):
            result = API.fetch_zai()
        self.assertEqual(result["windows"][0]["label"], "Session (5h)")
        self.assertEqual(result["money"][0]["cur"], "CNY")

    def test_unreadable_balance_is_never_a_number(self):
        for body in ({"success": False, "data": {}}, {"data": {"availableBalance": "n/a"}}, {"data": {}}):
            with self.fake_http(quota_exc=API._ProviderError("no coding plan"), cn=body, intl=body):
                with self.assertRaises(API._ProviderError):
                    API.fetch_zai()

    def test_quota_error_message_survives_when_balance_absent(self):
        with self.fake_http(quota_exc=API._ProviderError("当前用户不存在coding plan")):
            with self.assertRaises(API._ProviderError) as ctx:
                API.fetch_zai()
        self.assertIn("coding plan", str(ctx.exception))

    def test_rate_limit_propagates(self):
        with self.fake_http(quota_exc=API._RateLimited(60)):
            with self.assertRaises(API._RateLimited):
                API.fetch_zai()

    def test_usage_key_alias_is_first(self):
        calls = []

        def secret(*names):
            calls.append(names)
            return KEY

        with mock.patch.object(API, "_secret", side_effect=secret):
            with self.fake_http(quota_exc=API._ProviderError("x"), cn=balance_body()):
                API.fetch_zai()
        self.assertEqual(calls[0][0], "ZAI_USAGE_KEY")


if __name__ == "__main__":
    unittest.main()
