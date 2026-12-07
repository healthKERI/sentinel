# -*- encoding: utf-8 -*-
"""
sentinel.core.verifying module

HTTP server and verification logic for KERI event messages and CESR attachments.
"""

import falcon.asgi
from keri import help
from keri.core import parsing
from keri.core.serdering import SerderKERI
from keri.kering import Ilks
from keri.peer import exchanging

from sentinel.core.ipexing import IpexExtendedGrantHandler
from sentinel.core.roots_of_trust import RootsOfTrustConfig

logger = help.ogler.getLogger()

# Valid routes for verification
VALID_ROUTES = ["/ipex/grant/ext", "/essr/req"]


class EssrHandler:
    """Handler for /essr/req messages."""

    resource = "/essr/req"

    def __init__(self, hby, hab, rgy, params=None):
        """
        Initialize the ESSR handler.

        Args:
            hby: Habery instance
            hab: Hab instance
            rgy: Regery instance
            params: Optional additional parameters
        """
        self.hby = hby
        self.hab = hab
        self.rgy = rgy
        self.params = params or {}

    def handle(self, serder, attachments=None, essr=None):
        """
        Process ESSR request message.

        Parameters:
            serder (Serder): Serder of the ESSR protocol exn message
            attachments (list): list of tuples of root pathers and CESR SAD path attachments
            essr (bytes): essr attached bytes
        """
        logger.info(f"Processing ESSR request message said={serder.said}")
        # Basic validation - the message has already been parsed and verified
        # Additional processing can be added here as needed
        return


class VerifyResource:
    """Falcon resource for /verify endpoint."""

    def __init__(self, hby, hab, rgy, roots_config=None):
        """
        Initialize the verify resource.

        Args:
            hby: Habery instance
            hab: Hab instance
            rgy: Regery instance
            roots_config: Optional path to roots of trust configuration
        """
        self.hby = hby
        self.hab = hab
        self.rgy = rgy

        # Load roots of trust config if provided
        self.roots_config = None
        if roots_config:
            self.roots_config = RootsOfTrustConfig.load(roots_config)

        # Setup handlers for both routes
        self.ipex_handler = IpexExtendedGrantHandler(
            hby, hab, rgy, roots_config=self.roots_config
        )
        self.essr_handler = EssrHandler(hby, hab, rgy)

        # Setup Exchanger with both handlers
        self.exc = exchanging.Exchanger(
            hby=hby, handlers=[self.ipex_handler, self.essr_handler]
        )
        self.psr = parsing.Parser(exc=self.exc)

    async def on_post(self, req, resp):
        """
        POST /verify - Verify KERI message.

        Expects JSON body with:
            - event: KERI event message (dict)
            - attachment: CESR attachment (string)

        Returns:
            - status: "verified" on success
            - said: The SAID of the verified message
            - error: Error message on failure
        """
        try:
            body = await req.media
        except Exception as e:
            resp.status = falcon.HTTP_400
            resp.media = {"error": "Invalid JSON body", "details": str(e)}
            return

        event = body.get("event")
        attachment = body.get("attachment")

        if event is None:
            resp.status = falcon.HTTP_400
            resp.media = {"error": "Missing 'event' field"}
            return

        if attachment is None:
            resp.status = falcon.HTTP_400
            resp.media = {"error": "Missing 'attachment' field"}
            return

        # Create SerderKERI and validate
        try:
            serder = SerderKERI(sad=event)
        except Exception as e:
            resp.status = falcon.HTTP_400
            resp.media = {"error": "Invalid KERI event", "details": str(e)}
            return

        if serder.ilk != Ilks.exn:
            resp.status = falcon.HTTP_400
            resp.media = {"error": f"Not an exn message, got ilk={serder.ilk}"}
            return

        route = serder.ked.get("r")
        if route not in VALID_ROUTES:
            resp.status = falcon.HTTP_400
            resp.media = {
                "error": f"Invalid route: {route}",
                "valid_routes": VALID_ROUTES,
            }
            return

        # Build bytearray and parse
        try:
            atc = (
                attachment.encode("utf-8")
                if isinstance(attachment, str)
                else attachment
            )
            ims = bytearray(serder.raw)
            ims.extend(atc)

            self.psr.parseOne(ims=ims)
        except Exception as e:
            resp.status = falcon.HTTP_400
            resp.media = {"error": "Verification failed", "details": str(e)}
            return

        resp.media = {"status": "verified", "said": serder.said}


class VerifierServer:
    """Falcon ASGI server for verification endpoint."""

    def __init__(self, hby, hab, rgy, host, port, roots_config=None):
        """
        Initialize the verifier server.

        Args:
            hby: Habery instance
            hab: Hab instance
            rgy: Regery instance
            host: Host to bind to
            port: Port to listen on
            roots_config: Optional path to roots of trust configuration
        """
        self.host = host
        self.port = port
        self.hby = hby
        self.hab = hab
        self.rgy = rgy

        self.app = falcon.asgi.App()
        verify_resource = VerifyResource(hby, hab, rgy, roots_config)
        self.app.add_route("/verify", verify_resource)

    async def run(self):
        """Run server using uvicorn."""
        import uvicorn

        config = uvicorn.Config(
            self.app, host=self.host, port=self.port, log_level="info"
        )
        server = uvicorn.Server(config)
        await server.serve()
