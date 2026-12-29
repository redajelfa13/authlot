"""The API. It only ever listens on this PC. The role switcher ("as") is a demo, not a login."""

import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import date
from io import BytesIO
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import segno
from pydantic import BaseModel, Field

from .alerts import CITIES
from .chain import Halted
from .network import Network
from .network import Refused as NodeRefused
from .config import ROOT, Settings
from .service import Refused, Service

Org = Literal["fabricant", "distributeur", "pharmacie", "regulateur", "fabricant2", "pharmacie2"]
City = Literal[tuple(CITIES)]
LotNo = Annotated[str, Field(pattern=r"^[A-Z0-9-]{1,20}$")]
Serial = Annotated[str, Path(pattern=r"^[A-Z0-9-]{1,32}$")]


class Actor(BaseModel):
    org: Org = Field(alias="as")


class NewLot(Actor):
    lot: LotNo
    product_ref: str = Field(pattern=r"^[A-Z0-9-]{1,31}$")
    product_name: str = Field(min_length=1, max_length=60)
    quantity: int = Field(ge=1, le=1000)
    expiry: date


class Shipment(Actor):
    lot: LotNo
    to: Org
    quantity: int = Field(ge=1, le=1_000_000)


class Recall(Actor):
    reason: str = Field(min_length=1, max_length=200)


class Check(Actor):
    serial: str = Field(pattern=r"^[A-Z0-9-]{1,32}$")


class Code(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    city: City | None = None
    request_id: str | None = Field(None, pattern=r"^[0-9a-f-]{36}$")  # the same for every retry of one scan


class Empty(BaseModel):
    """A JSON body is required, so another web page cannot trigger these actions from the browser."""


class Reset(Empty):
    story: bool = False  # leave L-042 to be registered on screen
    request_id: str | None = Field(None, pattern=r"^[0-9a-f-]{36}$")


def create_app(settings: Settings | None = None, clock=time.time) -> FastAPI:
    service = Service(settings or Settings(), clock)

    @asynccontextmanager
    async def lifespan(app):
        service.start()
        yield

    app = FastAPI(title="AuthLot (démo)", lifespan=lifespan)
    app.state.service = service
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    @app.exception_handler(RequestValidationError)
    def invalid(request, error):  # the default answer would echo the input, secret code included
        return JSONResponse({"detail": "Requête invalide."}, 422)

    @app.exception_handler(Refused)
    def refused(request, error):
        return JSONResponse({"detail": str(error)}, 409)

    @app.exception_handler(sqlite3.IntegrityError)
    def duplicate(request, error):
        return JSONResponse({"detail": "Ce numéro de lot ou de série existe déjà."}, 409)

    @app.exception_handler(Halted)
    def halted(request, error):
        return JSONResponse({"detail": "Le registre ne produit plus de blocs. Réessayez."}, 503)

    def found(value):
        if value is None:
            raise HTTPException(404, "Introuvable.")
        return value

    @app.get("/api/box/{serial}")
    def look(serial: Serial):
        return service.look(serial)

    @app.post("/api/box/{serial}/verify")
    def verify(serial: Serial, body: Code, response: Response):
        answer = service.verify(serial, body.code, body.city, body.request_id)
        response.status_code = {"bloque": 429, "indisponible": 503}.get(answer["status"], 200)
        return answer

    @app.get("/api/box/{serial}/qr.svg")
    def qr(serial: Serial):
        out = BytesIO()
        segno.make(f"{service.settings.base_url}/b/{serial}", error="m").save(out, kind="svg", scale=4, border=2)
        return Response(out.getvalue(), media_type="image/svg+xml")

    @app.get("/api/accounts")
    def accounts():
        return service.accounts()

    @app.get("/api/stock/{org}")
    def stock(org: Org):
        return service.stock(org)

    @app.get("/api/lots")
    def lots():
        return service.lots()

    @app.post("/api/lots")
    def create_lot(body: NewLot):
        pdf = service.create_lot(body.org, body.lot, body.product_ref, body.product_name, body.quantity,
                                 body.expiry.isoformat())
        headers = {"Content-Disposition": f'attachment; filename="{body.lot}.pdf"', "Cache-Control": "no-store"}
        return Response(pdf, media_type="application/pdf", headers=headers)

    @app.get("/api/lots/{lot}")
    def lot(lot: LotNo):
        return found(service.lot_view(lot))

    @app.get("/api/lots/{lot}/events")
    def events(lot: LotNo):
        return service.events(lot)

    @app.get("/api/lots/{lot}/integrity")
    def integrity(lot: LotNo):
        return found(service.integrity(lot))

    @app.post("/api/lots/{lot}/recall")
    def recall(lot: LotNo, body: Recall):
        service.recall(body.org, lot, body.reason)
        return {}

    @app.get("/api/shipments")
    def shipments():
        return service.shipments()

    @app.post("/api/shipments")
    def ship(body: Shipment):
        service.ship(body.org, body.lot, body.to, body.quantity)
        return {}

    @app.post("/api/shipments/{shipment_id}/accept")
    def accept(shipment_id: int, body: Actor):
        service.accept(body.org, shipment_id)
        return {}

    @app.post("/api/pharmacy/check")
    def pharmacy_check(body: Check):
        return service.pharmacy_check(body.org, body.serial)

    @app.get("/api/pharmacy/box/{org}/{serial}")
    def pharmacy_look(org: Org, serial: str):
        return service.pharmacy_look(org, serial)

    @app.get("/api/alerts")
    def alerts():
        return service.all_alerts()

    @app.get("/api/demo/boxes")
    def demo_boxes():
        """The two on-screen labels and the undistributed one. These stand for printed boxes."""
        return service.demo_boxes()

    @app.post("/api/demo/tamper")
    def tamper(body: Empty):
        service.tamper()
        return {}

    network = Network(service.settings)

    @app.get("/api/network")
    def nodes():
        return network.status()

    @app.post("/api/network/{node}/stop")
    def stop_node(node: str, body: Empty):
        network.stop(node)
        return {}

    @app.post("/api/network/{node}/start")
    def start_node(node: str, body: Empty):
        network.start(node)
        return {}

    @app.exception_handler(NodeRefused)
    def node_refused(request, error):
        return JSONResponse({"detail": str(error)}, 409)

    @app.post("/api/demo/reset")
    def reset(body: Reset):
        return {"seconds": service.reset(body.story, body.request_id)}

    # the built interface, if there is one: any other path is a screen of the single page app
    dist = ROOT / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def screen(path: str):
            if path.startswith("api/"):
                raise HTTPException(404, "Introuvable.")
            return FileResponse(dist / "index.html")

    return app
