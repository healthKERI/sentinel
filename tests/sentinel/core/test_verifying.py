# -*- coding: utf-8 -*-
"""
Unit tests for sentinel.core.verifying module
"""

import unittest
from unittest.mock import Mock, patch

from keri.kering import Ilks

from sentinel.core.verifying import (
    VerifyResource,
    VerifierServer,
    EssrHandler,
    VALID_ROUTES,
)


class TestEssrHandler(unittest.TestCase):
    """Test cases for EssrHandler class"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_hby = Mock()
        self.mock_hab = Mock()
        self.mock_rgy = Mock()

    def test_init(self):
        """Test handler initialization"""
        handler = EssrHandler(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        self.assertEqual(handler.hby, self.mock_hby)
        self.assertEqual(handler.hab, self.mock_hab)
        self.assertEqual(handler.rgy, self.mock_rgy)
        self.assertEqual(handler.params, {})

    def test_init_with_params(self):
        """Test handler initialization with params"""
        params = {"key": "value"}
        handler = EssrHandler(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
            params=params,
        )

        self.assertEqual(handler.params, params)

    def test_resource(self):
        """Test handler resource attribute"""
        self.assertEqual(EssrHandler.resource, "/essr/req")

    def test_handle(self):
        """Test handler handle method"""
        handler = EssrHandler(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_serder = Mock()
        mock_serder.said = "ESaid123"

        # Should not raise
        result = handler.handle(mock_serder)
        self.assertIsNone(result)


class TestVerifyResource(unittest.IsolatedAsyncioTestCase):
    """Test cases for VerifyResource class"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_hby = Mock()
        self.mock_hab = Mock()
        self.mock_rgy = Mock()
        self.mock_rgy.reger = Mock()

    def _make_async_media(self, return_value=None, side_effect=None):
        """Create an awaitable property mock for req.media."""

        async def media_coro():
            if side_effect:
                raise side_effect
            return return_value

        return media_coro()

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    def test_init(self, mock_ipex_handler, mock_exchanger, mock_parser):
        """Test resource initialization"""
        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        self.assertEqual(resource.hby, self.mock_hby)
        self.assertEqual(resource.hab, self.mock_hab)
        self.assertEqual(resource.rgy, self.mock_rgy)
        self.assertIsNone(resource.roots_config)

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    async def test_on_post_missing_event(
        self, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with missing event field"""
        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media({"attachment": "-AAB..."})

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertEqual(mock_resp.media["error"], "Missing 'event' field")

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    async def test_on_post_missing_attachment(
        self, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with missing attachment field"""
        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media({"event": {}})

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertEqual(mock_resp.media["error"], "Missing 'attachment' field")

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    @patch("sentinel.core.verifying.SerderKERI")
    async def test_on_post_invalid_ilk(
        self, mock_serder_class, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with non-exn message"""
        mock_serder = Mock()
        mock_serder.ilk = "icp"  # Not exn
        mock_serder_class.return_value = mock_serder

        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media(
            {"event": {"v": "KERI10JSON...", "t": "icp"}, "attachment": "-AAB..."}
        )

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertIn("Not an exn message", mock_resp.media["error"])

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    @patch("sentinel.core.verifying.SerderKERI")
    async def test_on_post_invalid_route(
        self, mock_serder_class, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with invalid route"""
        mock_serder = Mock()
        mock_serder.ilk = Ilks.exn
        mock_serder.ked = {"r": "/invalid/route"}
        mock_serder_class.return_value = mock_serder

        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media(
            {
                "event": {"v": "KERI10JSON...", "t": "exn", "r": "/invalid/route"},
                "attachment": "-AAB...",
            }
        )

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertIn("Invalid route", mock_resp.media["error"])
        self.assertEqual(mock_resp.media["valid_routes"], VALID_ROUTES)

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    @patch("sentinel.core.verifying.SerderKERI")
    async def test_on_post_success_ipex_grant(
        self, mock_serder_class, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test successful POST with /ipex/grant/ext route"""
        mock_psr = Mock()
        mock_parser.return_value = mock_psr

        mock_serder = Mock()
        mock_serder.ilk = Ilks.exn
        mock_serder.ked = {"r": "/ipex/grant/ext"}
        mock_serder.raw = b'{"test": "data"}'
        mock_serder.said = "ESaid123"
        mock_serder_class.return_value = mock_serder

        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media(
            {
                "event": {"v": "KERI10JSON...", "t": "exn", "r": "/ipex/grant/ext"},
                "attachment": "-AAB...",
            }
        )

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertIsNone(mock_resp.status)  # Not set means 200 OK
        self.assertEqual(mock_resp.media["status"], "verified")
        self.assertEqual(mock_resp.media["said"], "ESaid123")

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    @patch("sentinel.core.verifying.SerderKERI")
    async def test_on_post_success_essr_req(
        self, mock_serder_class, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test successful POST with /essr/req route"""
        mock_psr = Mock()
        mock_parser.return_value = mock_psr

        mock_serder = Mock()
        mock_serder.ilk = Ilks.exn
        mock_serder.ked = {"r": "/essr/req"}
        mock_serder.raw = b'{"test": "data"}'
        mock_serder.said = "ESaid456"
        mock_serder_class.return_value = mock_serder

        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media(
            {
                "event": {"v": "KERI10JSON...", "t": "exn", "r": "/essr/req"},
                "attachment": "-AAB...",
            }
        )

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertIsNone(mock_resp.status)  # Not set means 200 OK
        self.assertEqual(mock_resp.media["status"], "verified")
        self.assertEqual(mock_resp.media["said"], "ESaid456")

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    @patch("sentinel.core.verifying.SerderKERI")
    async def test_on_post_parser_error(
        self, mock_serder_class, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with parser error"""
        mock_psr = Mock()
        mock_psr.parseOne.side_effect = Exception("Parse error")
        mock_parser.return_value = mock_psr

        mock_serder = Mock()
        mock_serder.ilk = Ilks.exn
        mock_serder.ked = {"r": "/ipex/grant/ext"}
        mock_serder.raw = b'{"test": "data"}'
        mock_serder.said = "ESaid123"
        mock_serder_class.return_value = mock_serder

        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media(
            {
                "event": {"v": "KERI10JSON...", "t": "exn", "r": "/ipex/grant/ext"},
                "attachment": "-AAB...",
            }
        )

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertEqual(mock_resp.media["error"], "Verification failed")
        self.assertIn("Parse error", mock_resp.media["details"])

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    async def test_on_post_invalid_json(
        self, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with invalid JSON body"""
        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        async def raise_error():
            raise Exception("Invalid JSON")

        mock_req = Mock()
        mock_req.media = raise_error()

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertEqual(mock_resp.media["error"], "Invalid JSON body")

    @patch("sentinel.core.verifying.parsing.Parser")
    @patch("sentinel.core.verifying.exchanging.Exchanger")
    @patch("sentinel.core.verifying.IpexExtendedGrantHandler")
    @patch("sentinel.core.verifying.SerderKERI")
    async def test_on_post_invalid_keri_event(
        self, mock_serder_class, mock_ipex_handler, mock_exchanger, mock_parser
    ):
        """Test POST with invalid KERI event"""
        mock_serder_class.side_effect = Exception("Invalid KERI event format")

        resource = VerifyResource(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
        )

        mock_req = Mock()
        mock_req.media = self._make_async_media(
            {"event": {"invalid": "data"}, "attachment": "-AAB..."}
        )

        mock_resp = Mock()
        mock_resp.status = None
        mock_resp.media = None

        await resource.on_post(mock_req, mock_resp)

        self.assertEqual(mock_resp.status, "400 Bad Request")
        self.assertEqual(mock_resp.media["error"], "Invalid KERI event")


class TestVerifierServer(unittest.TestCase):
    """Test cases for VerifierServer class"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_hby = Mock()
        self.mock_hab = Mock()
        self.mock_rgy = Mock()
        self.mock_rgy.reger = Mock()

    @patch("sentinel.core.verifying.VerifyResource")
    @patch("sentinel.core.verifying.falcon.asgi.App")
    def test_init(self, mock_app_class, mock_verify_resource):
        """Test server initialization"""
        mock_app = Mock()
        mock_app_class.return_value = mock_app

        server = VerifierServer(
            hby=self.mock_hby,
            hab=self.mock_hab,
            rgy=self.mock_rgy,
            host="127.0.0.1",
            port=9090,
        )

        self.assertEqual(server.host, "127.0.0.1")
        self.assertEqual(server.port, 9090)
        self.assertEqual(server.hby, self.mock_hby)
        self.assertEqual(server.hab, self.mock_hab)
        self.assertEqual(server.rgy, self.mock_rgy)
        mock_app.add_route.assert_called_once()


class TestValidRoutes(unittest.TestCase):
    """Test cases for valid routes constant"""

    def test_valid_routes_contains_ipex_grant(self):
        """Test that VALID_ROUTES contains /ipex/grant/ext"""
        self.assertIn("/ipex/grant/ext", VALID_ROUTES)

    def test_valid_routes_contains_essr_req(self):
        """Test that VALID_ROUTES contains /essr/req"""
        self.assertIn("/essr/req", VALID_ROUTES)

    def test_valid_routes_length(self):
        """Test that VALID_ROUTES has expected number of routes"""
        self.assertEqual(len(VALID_ROUTES), 2)


class TestBytearrayConstruction(unittest.TestCase):
    """Test cases for bytearray construction logic"""

    def test_bytearray_from_string_attachment(self):
        """Test bytearray construction with string attachment"""
        raw = b'{"test": "data"}'
        attachment = "-AAB..."

        atc = attachment.encode("utf-8")
        ims = bytearray(raw)
        ims.extend(atc)

        self.assertEqual(ims, bytearray(b'{"test": "data"}-AAB...'))

    def test_bytearray_from_bytes_attachment(self):
        """Test bytearray construction with bytes attachment"""
        raw = b'{"test": "data"}'
        attachment = b"-AAB..."

        atc = attachment
        ims = bytearray(raw)
        ims.extend(atc)

        self.assertEqual(ims, bytearray(b'{"test": "data"}-AAB...'))


if __name__ == "__main__":
    unittest.main()
