"""The list of sites simulation blocks may frame (Security model SD-7).

Anyone signed in may read it: the builder warns the author as they type. Only
admins change it.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from db.mongodb import get_db
from techlearn_common.audit import PLATFORM, record
from techlearn_common.mongo import reference
from utils import simulation_sites as sim
from utils.auth import get_current_user

router = APIRouter()


class SimulationSitesIn(BaseModel):
    sites: list[str]


@router.get("")
async def get_simulation_sites(
    current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    sites, is_default = await sim.load_sites(db)
    return {"sites": sites, "is_default": is_default}


@router.put("")
async def put_simulation_sites(
    body: SimulationSitesIn,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, role = current_user
    if role != "admin":
        raise HTTPException(
            status_code=403, detail="Only admins can change the simulation sites"
        )
    try:
        sites = sim.normalise_sites(body.sites)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    before, _ = await sim.load_sites(db)
    await db[sim.COLLECTION].update_one(
        {"_id": sim.DOC_ID},
        {
            "$set": {
                "sites": sites,
                "updated_at": datetime.now(UTC),
                "updated_by": reference(user_id),
            }
        },
        upsert=True,
    )
    if sites != before:
        await record(
            db,
            current_user,
            "settings.update",
            PLATFORM,
            changed_fields=["simulation_sites"],
        )
    return {"sites": sites, "is_default": False}
