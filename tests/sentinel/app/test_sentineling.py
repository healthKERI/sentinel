# -*- coding: utf-8 -*-
"""
Unit tests for sentinel.app.sentineling module
"""

import unittest
from unittest.mock import Mock, patch, AsyncMock

from keri.kering import Vrsn_1_0

from sentinel.app.sentineling import setup_local, setup_hk


class TestSetupLocal(unittest.IsolatedAsyncioTestCase):
    """Test cases for setup_local function"""

    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.Oobiery")
    @patch("sentinel.app.sentineling.LocalSocketListener")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_local_without_uxd(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_socket_listener_class,
        mock_oobiery_class,
        mock_regery_class,
    ):
        """Test setup_local without uxd flag returns watcher and oobiery"""
        # Setup mocks
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_hby.kvy = Mock()
        mock_hby.rvy = Mock()
        mock_hby.db = Mock()
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_oobiery = Mock()
        mock_oobiery_class.return_value = mock_oobiery

        # Call setup_local without uxd
        with (
            patch("sentinel.core.witnessing.Watcher") as mock_watcher_class,
            patch("sentinel.app.sentineling.startup", create=True) as mock_startup,
        ):
            mock_watcher = Mock()
            mock_watcher.rvy = Mock()
            mock_watcher_class.return_value = mock_watcher
            mock_startup.initialize_watched_credentials = AsyncMock()

            result = await setup_local(
                name="test",
                alias="testalias",
                base="/tmp/test",
                bran="testbran",
                uxd=False,
                export_dir="/tmp/export",
            )

            # Verify Watcher was created
            mock_watcher_class.assert_called_once_with(
                db=mock_db,
                hby=mock_hby,
                hab=mock_hab,
                rgy=mock_rgy,
                export_dir="/tmp/export",
                registrar_url=None,
            )

            # Verify Oobiery was created
            mock_oobiery_class.assert_called_once_with(
                hby=mock_hby, rvy=mock_watcher.rvy
            )

            # Verify LocalSocketListener was NOT created
            mock_socket_listener_class.assert_not_called()

            # Verify result contains watcher and oobiery
            self.assertIsInstance(result, list)
            self.assertEqual(len(result), 2)
            self.assertEqual(result[0], mock_watcher)
            self.assertEqual(result[1], mock_oobiery)

    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.Oobiery")
    @patch("sentinel.app.sentineling.LocalSocketListener")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_local_with_uxd(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_socket_listener_class,
        mock_oobiery_class,
        mock_regery_class,
    ):
        """Test setup_local with uxd flag returns watcher, oobiery, and socket listener"""
        # Setup mocks
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_hby.kvy = Mock()
        mock_hby.rvy = Mock()
        mock_hby.db = Mock()
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_oobiery = Mock()
        mock_oobiery_class.return_value = mock_oobiery

        mock_socket_listener = Mock()
        mock_socket_listener_class.return_value = mock_socket_listener

        # Call setup_local with uxd=True
        with (
            patch("sentinel.core.witnessing.Watcher") as mock_watcher_class,
            patch("sentinel.app.sentineling.startup", create=True) as mock_startup,
        ):
            mock_watcher = Mock()
            mock_watcher.rvy = Mock()
            mock_watcher_class.return_value = mock_watcher
            mock_startup.initialize_watched_credentials = AsyncMock()

            result = await setup_local(
                name="test",
                alias="testalias",
                base="/tmp/test",
                bran="testbran",
                uxd=True,
                export_dir="/tmp/export",
            )

            # Verify Watcher was created
            mock_watcher_class.assert_called_once_with(
                db=mock_db,
                hby=mock_hby,
                hab=mock_hab,
                rgy=mock_rgy,
                export_dir="/tmp/export",
                registrar_url=None,
            )

            # Verify Oobiery was created
            mock_oobiery_class.assert_called_once_with(
                hby=mock_hby, rvy=mock_watcher.rvy
            )

            # Verify LocalSocketListener was created
            expected_socket_path = f"/tmp/sentinel_{mock_hab.pre[-8:]}.sock"
            mock_socket_listener_class.assert_called_once_with(
                hby=mock_hby,
                watcher=mock_watcher,
                db=mock_db,
                socket_path=expected_socket_path,
                poll_interval=0.5,
            )

            # Verify result contains all three services
            self.assertIsInstance(result, list)
            self.assertEqual(len(result), 3)
            self.assertEqual(result[0], mock_watcher)
            self.assertEqual(result[1], mock_oobiery)
            self.assertEqual(result[2], mock_socket_listener)

    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.Oobiery")
    @patch("sentinel.app.sentineling.LocalSocketListener")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_local_alias_not_found(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_socket_listener_class,
        mock_oobiery_class,
        mock_regery_class,
    ):
        """Test setup_local creates hab when alias is not found"""
        # Setup mocks - habByName returns None, makeHab creates a new hab
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = None
        mock_hby.makeHab.return_value = mock_hab
        mock_hby.kvy = Mock()
        mock_hby.rvy = Mock()
        mock_hby.db = Mock()
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_oobiery = Mock()
        mock_oobiery_class.return_value = mock_oobiery

        # Call setup_local
        with (
            patch("sentinel.core.witnessing.Watcher") as mock_watcher_class,
            patch("sentinel.app.sentineling.startup", create=True) as mock_startup,
        ):
            mock_watcher = Mock()
            mock_watcher.rvy = Mock()
            mock_watcher_class.return_value = mock_watcher
            mock_startup.initialize_watched_credentials = AsyncMock()

            result = await setup_local(
                name="test",
                alias="testalias",
                base="/tmp/test",
                bran="testbran",
                uxd=False,
            )

            # Verify makeHab was called to create the hab
            mock_hby.makeHab.assert_called_once_with(
                name="testalias", transferable=False, version=Vrsn_1_0
            )

            # Verify result is successful (watcher + oobiery)
            self.assertIsInstance(result, list)
            self.assertEqual(len(result), 2)


class TestSetupHk(unittest.IsolatedAsyncioTestCase):
    """Test cases for setup_hk function"""

    def setUp(self):
        """Set up test fixtures"""
        self.name = "testsentinel"
        self.alias = "testalias"
        self.server_name = "keriguard"
        self.server_alias = "keriguard"
        self.base = "/tmp/test"
        self.bran = "testbran"
        self.port = 8080

    @patch("sentinel.app.sentineling.startup", create=True)
    @patch("sentinel.app.sentineling.SaaSCredentialLoader")
    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.ObvsSocketListener")
    @patch("sentinel.app.sentineling.WatchedAdjudicationPoller")
    @patch("sentinel.app.sentineling.APIClient")
    @patch("sentinel.app.sentineling.HealthKERIConfig")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_hk_without_uxd(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_config_class,
        mock_api_client_class,
        mock_poller_class,
        mock_socket_listener_class,
        mock_regery_class,
        mock_saas_loader_class,
        mock_startup,
    ):
        """Test setup_hk without uxd flag returns only poller"""
        # Setup mocks
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_config = Mock()
        mock_config.protected_url = "https://api.example.com"
        mock_config.api_aid = "EAPIRoot123"
        mock_config_class.get_instance.return_value = mock_config

        mock_essr = Mock()
        mock_api_client_class.return_value = mock_essr

        mock_saas_loader = Mock()
        mock_saas_loader_class.return_value = mock_saas_loader

        mock_poller = Mock()
        mock_poller_class.return_value = mock_poller

        mock_startup.initialize_watched_credentials = AsyncMock()

        # Call setup_hk without uxd
        result = await setup_hk(
            name=self.name,
            alias=self.alias,
            base=self.base,
            bran=self.bran,
            uxd=False,
            export_dir="/tmp/export",
        )

        # Verify Habery initialization with name directly
        mock_habery_class.assert_called_once_with(
            name=self.name, base=self.base, bran=self.bran
        )

        # Verify habByName called with alias directly
        mock_hby.habByName.assert_called_once_with(self.alias)

        # Verify SentinelBaser initialization
        mock_baser_class.assert_called_once_with(name=self.name, headDirPath=self.base)

        # Verify HealthKERIConfig usage
        mock_config_class.get_instance.assert_called_once()

        # Verify APIClient initialization
        mock_api_client_class.assert_called_once_with(
            url=mock_config.protected_url,
            root=mock_config.api_aid,
            hby=mock_hby,
            hab=mock_hab,
        )

        # Verify SaaSCredentialLoader initialization
        mock_saas_loader_class.assert_called_once_with(
            hby=mock_hby,
            hab=mock_hab,
            rgy=mock_rgy,
            export_dir="/tmp/export",
            essr=mock_essr,
        )

        # Verify WatchedAdjudicationPoller initialization with saas_loader
        mock_poller_class.assert_called_once_with(
            hby=mock_hby,
            rgy=mock_rgy,
            essr=mock_essr,
            db=mock_db,
            poll_interval=15.0,
            export_dir="/tmp/export",
            saas_loader=mock_saas_loader,
        )

        # Verify ObvsSocketListener was NOT created
        mock_socket_listener_class.assert_not_called()

        # Verify result contains only poller
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], mock_poller)

    @patch("sentinel.app.sentineling.startup", create=True)
    @patch("sentinel.app.sentineling.SaaSCredentialLoader")
    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.ObvsSocketListener")
    @patch("sentinel.app.sentineling.WatchedAdjudicationPoller")
    @patch("sentinel.app.sentineling.APIClient")
    @patch("sentinel.app.sentineling.HealthKERIConfig")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_hk_with_uxd(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_config_class,
        mock_api_client_class,
        mock_poller_class,
        mock_socket_listener_class,
        mock_regery_class,
        mock_saas_loader_class,
        mock_startup,
    ):
        """Test setup_hk with uxd flag returns both poller and socket listener"""
        # Setup mocks
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_config = Mock()
        mock_config.protected_url = "https://api.example.com"
        mock_config.api_aid = "EAPIRoot123"
        mock_config_class.get_instance.return_value = mock_config

        mock_essr = Mock()
        mock_api_client_class.return_value = mock_essr

        mock_saas_loader = Mock()
        mock_saas_loader_class.return_value = mock_saas_loader

        mock_poller = Mock()
        mock_poller_class.return_value = mock_poller

        mock_socket_listener = Mock()
        mock_socket_listener_class.return_value = mock_socket_listener

        mock_startup.initialize_watched_credentials = AsyncMock()

        # Call setup_hk with uxd=True
        result = await setup_hk(
            name=self.name,
            alias=self.alias,
            base=self.base,
            bran=self.bran,
            uxd=True,
            export_dir="/tmp/export",
        )

        # Verify Habery initialization with name directly
        mock_habery_class.assert_called_once_with(
            name=self.name, base=self.base, bran=self.bran
        )

        # Verify habByName called with alias directly
        mock_hby.habByName.assert_called_once_with(self.alias)

        # Verify SentinelBaser initialization
        mock_baser_class.assert_called_once_with(name=self.name, headDirPath=self.base)

        # Verify HealthKERIConfig usage
        mock_config_class.get_instance.assert_called_once()

        # Verify APIClient initialization
        mock_api_client_class.assert_called_once_with(
            url=mock_config.protected_url,
            root=mock_config.api_aid,
            hby=mock_hby,
            hab=mock_hab,
        )

        # Verify WatchedAdjudicationPoller initialization with saas_loader
        mock_poller_class.assert_called_once_with(
            hby=mock_hby,
            rgy=mock_rgy,
            essr=mock_essr,
            db=mock_db,
            poll_interval=15.0,
            export_dir="/tmp/export",
            saas_loader=mock_saas_loader,
        )

        # Verify ObvsSocketListener initialization (no longer receives registrar_url)
        expected_socket_path = f"/tmp/sentinel_{mock_hab.pre[-8:]}.sock"
        mock_socket_listener_class.assert_called_once_with(
            hby=mock_hby,
            essr=mock_essr,
            db=mock_db,
            socket_path=expected_socket_path,
            poll_interval=0.5,
            export_dir="/tmp/export",
        )

        # Verify result contains both services
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], mock_poller)
        self.assertEqual(result[1], mock_socket_listener)

    @patch("sentinel.app.sentineling.startup", create=True)
    @patch("sentinel.app.sentineling.SaaSCredentialLoader")
    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.ObvsSocketListener")
    @patch("sentinel.app.sentineling.WatchedAdjudicationPoller")
    @patch("sentinel.app.sentineling.APIClient")
    @patch("sentinel.app.sentineling.HealthKERIConfig")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_hk_with_socket_dir(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_config_class,
        mock_api_client_class,
        mock_poller_class,
        mock_socket_listener_class,
        mock_regery_class,
        mock_saas_loader_class,
        mock_startup,
    ):
        """Test setup_hk honors the socket_dir override"""
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_habery_class.return_value = mock_hby

        mock_config = Mock()
        mock_config.protected_url = "https://api.example.com"
        mock_config.api_aid = "EAPIRoot123"
        mock_config_class.get_instance.return_value = mock_config

        mock_startup.initialize_watched_credentials = AsyncMock()

        await setup_hk(
            name=self.name,
            alias=self.alias,
            base=self.base,
            bran=self.bran,
            uxd=True,
            export_dir="/tmp/export",
            socket_dir="/custom/socket/dir",
        )

        # Habery is unaffected by the socket_dir override
        mock_habery_class.assert_called_once_with(
            name=self.name, base=self.base, bran=self.bran
        )

        # Socket listens under the custom socket_dir, not /tmp
        expected_socket_path = f"/custom/socket/dir/sentinel_{mock_hab.pre[-8:]}.sock"
        call_kwargs = mock_socket_listener_class.call_args[1]
        self.assertEqual(call_kwargs["socket_path"], expected_socket_path)

    @patch("sentinel.app.sentineling.startup", create=True)
    @patch("sentinel.app.sentineling.SaaSCredentialLoader")
    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.ObvsSocketListener")
    @patch("sentinel.app.sentineling.WatchedAdjudicationPoller")
    @patch("sentinel.app.sentineling.APIClient")
    @patch("sentinel.app.sentineling.HealthKERIConfig")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_hk_alias_not_found(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_config_class,
        mock_api_client_class,
        mock_poller_class,
        mock_socket_listener_class,
        mock_regery_class,
        mock_saas_loader_class,
        mock_startup,
    ):
        """Test setup_hk raises ValueError when alias is not found"""
        # Setup mocks - habByName returns None
        mock_hby = Mock()
        mock_hby.habByName.return_value = None
        mock_habery_class.return_value = mock_hby

        # Call setup_hk and expect ValueError
        with self.assertRaises(ValueError) as context:
            await setup_hk(
                name=self.name,
                alias=self.alias,
                base=self.base,
                bran=self.bran,
                uxd=False,
                export_dir="/tmp/export",
            )

        # Verify error message (updated to match new code)
        self.assertEqual(
            str(context.exception),
            f"Sentinel alias '{self.alias}' not found in Habery '{self.name}'",
        )

        # Verify habByName was called with alias directly
        mock_hby.habByName.assert_called_once_with(self.alias)

        # Verify subsequent initialization was not called
        mock_baser_class.assert_not_called()
        mock_config_class.get_instance.assert_not_called()
        mock_api_client_class.assert_not_called()
        mock_poller_class.assert_not_called()
        mock_socket_listener_class.assert_not_called()

    @patch("sentinel.app.sentineling.startup", create=True)
    @patch("sentinel.app.sentineling.SaaSCredentialLoader")
    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.ObvsSocketListener")
    @patch("sentinel.app.sentineling.WatchedAdjudicationPoller")
    @patch("sentinel.app.sentineling.APIClient")
    @patch("sentinel.app.sentineling.HealthKERIConfig")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_hk_socket_path_uses_hab_pre(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_config_class,
        mock_api_client_class,
        mock_poller_class,
        mock_socket_listener_class,
        mock_regery_class,
        mock_saas_loader_class,
        mock_startup,
    ):
        """Test that socket path uses hab.pre instead of name parameter"""
        # Setup mocks with specific pre value
        mock_hab = Mock()
        mock_hab.pre = "ECustomPrefix456"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_config = Mock()
        mock_config.protected_url = "https://api.example.com"
        mock_config.api_aid = "EAPIRoot123"
        mock_config_class.get_instance.return_value = mock_config

        mock_essr = Mock()
        mock_api_client_class.return_value = mock_essr

        mock_saas_loader = Mock()
        mock_saas_loader_class.return_value = mock_saas_loader

        mock_poller = Mock()
        mock_poller_class.return_value = mock_poller

        mock_socket_listener = Mock()
        mock_socket_listener_class.return_value = mock_socket_listener

        mock_startup.initialize_watched_credentials = AsyncMock()

        # Call setup_hk with uxd=True
        await setup_hk(
            name="different_name",
            alias=self.alias,
            base=self.base,
            bran=self.bran,
            uxd=True,
            export_dir="/tmp/export",
        )

        # Verify socket path uses hab.pre, not name
        expected_socket_path = "/tmp/sentinel_refix456.sock"
        mock_socket_listener_class.assert_called_once()
        call_kwargs = mock_socket_listener_class.call_args[1]
        self.assertEqual(call_kwargs["socket_path"], expected_socket_path)

    @patch("sentinel.app.sentineling.startup", create=True)
    @patch("sentinel.app.sentineling.SaaSCredentialLoader")
    @patch("sentinel.app.sentineling.credentialing.Regery")
    @patch("sentinel.app.sentineling.ObvsSocketListener")
    @patch("sentinel.app.sentineling.WatchedAdjudicationPoller")
    @patch("sentinel.app.sentineling.APIClient")
    @patch("sentinel.app.sentineling.HealthKERIConfig")
    @patch("sentinel.app.sentineling.SentinelBaser")
    @patch("sentinel.app.sentineling.habbing.Habery")
    async def test_setup_hk_returns_services_list_type(
        self,
        mock_habery_class,
        mock_baser_class,
        mock_config_class,
        mock_api_client_class,
        mock_poller_class,
        mock_socket_listener_class,
        mock_regery_class,
        mock_saas_loader_class,
        mock_startup,
    ):
        """Test that setup_hk returns a list"""
        # Setup mocks
        mock_hab = Mock()
        mock_hab.pre = "ETestAIDPrefix123"
        mock_hby = Mock()
        mock_hby.habByName.return_value = mock_hab
        mock_habery_class.return_value = mock_hby

        mock_db = Mock()
        mock_baser_class.return_value = mock_db

        mock_rgy = Mock()
        mock_regery_class.return_value = mock_rgy

        mock_config = Mock()
        mock_config.protected_url = "https://api.example.com"
        mock_config.api_aid = "EAPIRoot123"
        mock_config_class.get_instance.return_value = mock_config

        mock_essr = Mock()
        mock_api_client_class.return_value = mock_essr

        mock_saas_loader = Mock()
        mock_saas_loader_class.return_value = mock_saas_loader

        mock_poller = Mock()
        mock_poller_class.return_value = mock_poller

        mock_startup.initialize_watched_credentials = AsyncMock()

        # Call setup_hk
        result = await setup_hk(
            name=self.name,
            alias=self.alias,
            base=self.base,
            bran=self.bran,
            uxd=False,
            export_dir="/tmp/export",
        )

        # Verify return type
        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0)


if __name__ == "__main__":
    unittest.main()
