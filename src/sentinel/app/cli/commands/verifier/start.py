# -*- encoding: utf-8 -*-
"""
sentinel.app.cli.commands.verifier.start module

CLI command for starting the verifier HTTP endpoint.
"""

import argparse
import asyncio
import logging
import signal

from keri import help
from keri.app.cli.common import existing
from keri.vdr.credentialing import Regery

from sentinel.core.verifying import VerifierServer

d = "Start Sentinel verifier HTTP endpoint"
parser = argparse.ArgumentParser(description=d)
parser.set_defaults(handler=lambda args: launch(args))
parser.add_argument(
    "--host",
    "-H",
    help="Host to bind to",
    default="0.0.0.0",
)
parser.add_argument(
    "--port",
    "-p",
    type=int,
    help="Port to listen on",
    default=8080,
)
parser.add_argument(
    "--name",
    "-n",
    help="Name of the database environment",
    required=True,
)
parser.add_argument(
    "--alias",
    "-a",
    help="Human readable alias for the identifier prefix",
    required=True,
)
parser.add_argument(
    "--base",
    "-b",
    help="Additional optional prefix to file location of KERI keystore",
    default="",
)
parser.add_argument(
    "--passcode",
    help="22 character encryption passcode for keystore (is not saved)",
    dest="bran",
    default=None,
)
parser.add_argument(
    "--passcode-file",
    help="Path to a file containing the encryption passcode for keystore",
    default=None,
)
parser.add_argument(
    "--roots-of-trust",
    help="Path to roots of trust configuration file",
    default=None,
)
parser.add_argument(
    "--loglevel",
    action="store",
    required=False,
    default="INFO",
    help="Set log level to DEBUG | INFO | WARNING | ERROR | CRITICAL. Default is INFO",
)

FORMAT = "%(asctime)s [sentinel-verifier] %(levelname)-8s %(message)s"


def _read_passcode_file(path: str) -> str:
    """Read passcode from file."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def launch(args):
    """Launch the verifier HTTP server."""
    # Resolve passcode from file if provided
    if args.bran is None and args.passcode_file:
        args.bran = _read_passcode_file(args.passcode_file)

    # Setup logging
    help.ogler.level = logging.getLevelName(args.loglevel)
    base_formatter = logging.Formatter(FORMAT)
    base_formatter.default_msec_format = None
    help.ogler.baseConsoleHandler.setFormatter(base_formatter)

    logger = help.ogler.getLogger()
    logger.info(f"Starting Sentinel verifier on {args.host}:{args.port}")

    asyncio.run(async_run_verifier(args))

    logger.info("Sentinel verifier stopped")


async def async_run_verifier(args):
    """Async runner for the verifier server."""
    logger = help.ogler.getLogger()

    with existing.existingHab(args.name, args.alias, args.base, args.bran) as (
        hby,
        hab,
    ):
        rgy = Regery(hby, args.name)

        server = VerifierServer(
            hby=hby,
            hab=hab,
            rgy=rgy,
            host=args.host,
            port=args.port,
            roots_config=args.roots_of_trust,
        )

        # Setup signal handlers for graceful shutdown
        shutdown_event = asyncio.Event()

        def handle_signal(signum, frame):
            logger.info(f"Received signal {signum}, initiating shutdown...")
            shutdown_event.set()

        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)

        try:
            # Run server until shutdown
            server_task = asyncio.create_task(server.run())
            shutdown_task = asyncio.create_task(shutdown_event.wait())

            done, pending = await asyncio.wait(
                [server_task, shutdown_task],
                return_when=asyncio.FIRST_COMPLETED,
            )

            # Cancel pending tasks
            for task in pending:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        except Exception as e:
            logger.exception(f"Error in verifier server: {e}")
            raise
