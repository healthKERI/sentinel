# -*- encoding: utf-8 -*-
"""
KERI
sentinel.app.cli.commands module

"""

import argparse

import requests
from keri import help
from keri.app import Organizer
from keri.cli.common import existing

from sentinel.framework.watching import LocalWatcherConnector

logger = help.ogler.getLogger()

parser = argparse.ArgumentParser(
    description="Add AID or Alias to list of AIDs for a watcher to watch"
)
parser.set_defaults(handler=lambda args: add(args))

parser.add_argument(
    "--name",
    "-n",
    help="keystore name and file location of KERI keystore",
    required=True,
)
parser.add_argument(
    "--alias",
    "-a",
    help="human readable alias for the identifier to whom the credential was issued",
    required=True,
)
parser.add_argument(
    "--base",
    "-b",
    help="additional optional prefix to file location of KERI keystore",
    required=False,
    default="",
)
parser.add_argument(
    "--passcode",
    "-p",
    help="22 character encryption passcode for keystore (is not saved)",
    dest="bran",
    default=None,
)  # passcode => bran
parser.add_argument(
    "--socket-dir",
    help="directory containing the sentinel's unix domain socket",
    required=False,
    default="/tmp",
)
parser.add_argument(
    "--watcher", "-w", help="the watcher AID or alias to add to", required=True
)
parser.add_argument("--watched", "-W", help="the watched AID or alias to add")
parser.add_argument("--oobi", "-o", help="the OOBI for the watched AID")
parser.add_argument(
    "--url",
    "-u",
    help="The HTTP/CESR endpoint to PUT the registration",
    required=False,
    default=None,
)


def add(args):
    """Command line handler for adding an aid to a watcher's list of AIds to watch

    Parameters:
        args(Namespace): parsed command line arguments

    """
    with existing.existingHab(args.name, args.alias, args.base, args.bran) as (
        hby,
        hab,
    ):
        org = Organizer(hby=hby)
        watr = ""
        if args.watcher in hby.kevers:
            watr = args.watcher
        else:
            contacts = org.find("alias", args.watcher)
            for contact in contacts:
                if contact["alias"] == args.watcher:
                    watr = contact["id"]

        if not watr:
            raise ValueError(f"unknown watcher {args.watcher}")

        watd = ""
        if args.watched in hby.kevers:
            watd = args.watched
        else:
            contacts = org.find("alias", args.watched)
            for contact in contacts:
                if contact["alias"] == args.watched:
                    watd = contact["id"]

        if not watd:
            raise ValueError(f"unknown watched {args.watched}")

        local_watcher_connector = LocalWatcherConnector(
            hby, hab, watr, socket_dir=args.socket_dir
        )
        msg = local_watcher_connector.watch(watd, args.oobi)

        if args.url:
            response = requests.put(args.url, data=msg)
            if response.status_code != 204:
                raise RuntimeError(f"Failed to register with watcher: {response.text}")
