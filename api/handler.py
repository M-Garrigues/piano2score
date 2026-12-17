"""Point d'entrée de la Lambda piano2score-api : HTTP seulement (Function URL derrière CloudFront)."""
from __future__ import annotations

import routes  # noqa: F401  (enregistre les routes)
import web


def lambda_handler(event: dict, context=None) -> dict:
    if "requestContext" in event and "http" in event.get("requestContext", {}):
        return web.dispatch(event)
    raise ValueError("événement inconnu")
