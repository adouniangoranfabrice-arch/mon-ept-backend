"""Routes /api/bavardages — pointage des élèves qui ont bavardé, par classe et par jour de cours."""
from fastapi import APIRouter

from ...application.bavardages.enregistrer_bavardages import EnregistrerBavardages
from ..dependencies import cas_usage
from ..schemas.bavardage import BavardageOut, PointageBavardagesIn

router = APIRouter(prefix="/bavardages", tags=["bavardages"])


@router.put(
    "",
    response_model=list[BavardageOut],
    summary="Pointer les bavardages d'un cours (remplace le pointage de cette classe ce jour-là)",
)
def pointer(payload: PointageBavardagesIn, cas: EnregistrerBavardages = cas_usage(EnregistrerBavardages)):
    return cas.executer(payload.classe_id, payload.date, payload.eleve_ids)
