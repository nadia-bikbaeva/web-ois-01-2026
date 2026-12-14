from fastapi import APIRouter, HTTPException, status

from app import storage
from app.schemas import Club, ClubCreate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Клуб не найден"}}
NAME_CONFLICT = {
    409: {"model": ErrorResponse, "description": "Клуб с таким названием уже есть (без учёта регистра)"}
}


def get_club_or_404(club_id: int) -> dict:
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


def check_name_free(name: str, club_id: int | None = None) -> None:
    for other in storage.CLUBS.values():
        if other["id"] != club_id and other["name"].casefold() == name.casefold():
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"Клуб с названием «{other['name']}» уже существует"
            )


@router.get("/clubs", response_model=list[Club], summary="Клубы")
def list_clubs():
    return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={404: {"model": ErrorResponse, "description": "Клуб не найден"}},
    summary="Один клуб",
)
def get_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.post(
    "/clubs",
    response_model=Club,
    status_code=status.HTTP_201_CREATED,
    responses=NAME_CONFLICT,
    summary="Создать клуб",
)
def create_club(payload: ClubCreate):
    """Название от 2 до 100 символов, пробелы по краям обрезаются.
    Названия уникальны без учёта регистра: «IT-клуб» и «it-клуб» — один и тот же клуб."""
    check_name_free(payload.name)
    club = {"id": storage.next_club_id(), "name": payload.name}
    storage.CLUBS[club["id"]] = club
    return club


@router.patch(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**NOT_FOUND, **NAME_CONFLICT},
    summary="Переименовать клуб",
)
def rename_club(club_id: int, payload: ClubCreate):
    """Меняет только название. Новое название не должно быть занято другим клубом
    (без учёта регистра); своё собственное название в другом регистре допустимо."""
    club = get_club_or_404(club_id)
    check_name_free(payload.name, club_id=club_id)
    club["name"] = payload.name
    return club


@router.delete(
    "/clubs/{club_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **NOT_FOUND,
        409: {
            "model": ErrorResponse,
            "description": "У клуба есть мероприятия — удаление запрещено, в detail указано их число",
        },
    },
    summary="Удалить клуб",
)
def delete_club(club_id: int):
    """Удаляет клуб без мероприятий. Если мероприятия есть — 409 с их количеством."""
    club = get_club_or_404(club_id)
    events_count = sum(1 for e in storage.EVENTS.values() if e["club_id"] == club_id)
    if events_count:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Нельзя удалить клуб «{club['name']}»: у него {events_count} мероприятий",
        )
    del storage.CLUBS[club_id]


@router.get("/rooms", response_model=list[Room], summary="Аудитории")
def list_rooms():
    return list(storage.ROOMS.values())
