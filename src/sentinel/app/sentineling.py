# -*- coding: utf-8 -*-
"""
sentinel.app.sentineling module

"""

import os
from typing import List

from kept.hk.configing import HealthKERIConfig
from kept.hk.essring import APIClient
from keri import help
from keri.kering import Vrsn_1_0
from keri.app import habbing
from keri.vdr import credentialing

from sentinel.core.credentialing import SaaSCredentialLoader
from sentinel.core.oobiing import Oobiery
from sentinel.core.watching import WatchedAdjudicationPoller, ObvsSocketListener
from sentinel.core.witnessing import LocalSocketListener
from sentinel.db.basing import SentinelBaser
from sentinel.framework.watching import sentinel_socket_filename

logger = help.ogler.getLogger()


class UnsupportedOperation(Exception):
    pass


async def setup_local(
    name: str,
    alias: str,
    base: str,
    bran: str,
    uxd: bool,
    export_dir: str = "/usr/local/sentinel",
    registrar_url: str | None = None,
    socket_dir: str = "/tmp",
) -> List:
    """
    Setup sentinel watcher configuration for KERI local watching.

    Configures a sentinel instance that monitors KERI events using direct witness querying.

    Parameters:
        name: The name of the sentinel instance
        alias: The alias identifier for the sentinel
        base: The base directory path for sentinel data storage
        bran: The passcode for the sentinel instance
        uxd: Flag indicating whether to use Unix domain socket
        export_dir: Directory for exporting CESR files (default: /usr/local/sentinel)
        registrar_url: URL for Registrar if available
        socket_dir: Directory containing the uxd listener's socket (default: /tmp)

    Returns:
        List: A list of configured services for the sentinel instance

    """
    from sentinel.core.witnessing import Watcher

    services = list()

    # Create Habery for managing identifiers
    hby = habbing.Habery(name=name, base=base, bran=bran)
    hab = hby.habByName(alias)
    if hab is None:
        hab = hby.makeHab(name=alias, transferable=False, version=Vrsn_1_0)

    logger.info(f"Local watcher AID: {hab.pre}")

    # Create credential regery support
    rgy = credentialing.Regery(hby=hby, name=name, base=base)

    # Create database for watcher-specific data
    db = SentinelBaser(name=name, headDirPath=base)

    # Create local Watcher for direct witness querying
    watcher = Watcher(
        db=db,
        hby=hby,
        hab=hab,
        rgy=rgy,
        export_dir=export_dir,
        registrar_url=registrar_url,
    )
    services.append(watcher)

    oobiery = Oobiery(hby=hby, rvy=watcher.rvy)
    services.append(oobiery)

    # Initialize watched identifiers on startup
    if registrar_url:
        logger.info("Running startup adjudication and credential scan (local mode)")
        from sentinel.app import startup

        await startup.initialize_watched_credentials(
            hby=hby,
            hab=hab,
            rgy=rgy,
            db=db,
            export_dir=export_dir,
            registrar_url=registrar_url,
            essr=None,  # Local mode doesn't use essr
            saas_loader=None,
        )
    else:
        logger.info("No registrar URL configured, skipping credential scan")

    # Optional: Unix domain socket listener for real-time updates
    if uxd:
        socket_path = os.path.join(socket_dir, sentinel_socket_filename(hab.pre))
        socket_listener = LocalSocketListener(
            hby=hby, watcher=watcher, db=db, socket_path=socket_path, poll_interval=0.5
        )
        services.append(socket_listener)

    return services


async def setup_hk(
    name: str,
    alias: str,
    base: str,
    bran: str,
    uxd: bool,
    export_dir: str,
    socket_dir: str = "/tmp",
) -> List:
    """
    Setup sentinel watcher configuration for healthKERI SaaS mode.

    Parameters:
        name: Sentinel keystore name (e.g. "keriguard-sentinel")
        alias: Sentinel identifier alias (e.g. "keriguard-sentinel")
        base: Base directory path for KERI keystore storage
        bran: Passcode for the sentinel keystore
        uxd: Listen on Unix domain socket
        export_dir: Directory for exporting CESR credential files
        socket_dir: Directory containing the uxd listener's socket (default: /tmp)

    Returns:
        List: Configured services for the sentinel instance

    """
    services = list()
    hby = habbing.Habery(name=name, base=base, bran=bran)
    hab = hby.habByName(alias)
    if not hab:
        raise ValueError(f"Sentinel alias '{alias}' not found in Habery '{name}'")

    rgy = credentialing.Regery(hby=hby, name=name, base=base)
    db = SentinelBaser(name=name, headDirPath=base)

    config = HealthKERIConfig.get_instance()
    logger.info(
        f"Initializing sentinel services: {hab.pre} connecting to {config.protected_url}: {config.api_aid}"
    )
    essr = APIClient(url=config.protected_url, root=config.api_aid, hby=hby, hab=hab)

    saas_loader = SaaSCredentialLoader(
        hby=hby, hab=hab, rgy=rgy, export_dir=export_dir, essr=essr
    )

    poller = WatchedAdjudicationPoller(
        hby=hby,
        rgy=rgy,
        essr=essr,
        db=db,
        poll_interval=15.0,
        export_dir=export_dir,
        saas_loader=saas_loader,
    )

    services.append(poller)

    # Initialize watched identifiers on startup
    logger.info("Running startup adjudication and credential scan (healthKERI mode)")
    from sentinel.app import startup

    await startup.initialize_watched_credentials(
        hby=hby,
        hab=hab,
        rgy=rgy,
        db=db,
        export_dir=export_dir,
        essr=essr,
        saas_loader=saas_loader,
        registrar_url=None,
    )

    if uxd:
        socket_path = os.path.join(socket_dir, sentinel_socket_filename(hab.pre))
        socket_listener = ObvsSocketListener(
            hby=hby,
            essr=essr,
            db=db,
            socket_path=socket_path,
            poll_interval=0.5,
            export_dir=export_dir,
        )
        services.append(socket_listener)

    return services
