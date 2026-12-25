"""Creating, listing, editing and deleting short links, plus their click statistics."""
from datetime import timedelta
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import current_user, get_db
from app.models import Click, Link, User, utcnow
from app.schemas import DayCount, LinkCreate, LinkList, LinkOut, LinkUpdate, NameCount, Stats, Summary
from app.urls import clean_alias, clean_url, generate_code

router = APIRouter(prefix="/api", tags=["links"])


def to_out(link: Link, clicks: int, origin: str) -> LinkOut:
    return LinkOut(id=link.id, code=link.code, short_url=f"{origin}/{link.code}",
                   target_url=link.target_url, created_at=link.created_at,
                   expires_at=link.expires_at, clicks=clicks)


def own_link(db: Session, user: User, link_id: int) -> Link:
    """404 (not 403) for someone else's link, so ids can't be probed."""
    link = db.scalar(select(Link).where(Link.id == link_id, Link.user_id == user.id))
    if link is None:
        raise HTTPException(404, "Link not found")
    return link


def checked_url(request: Request, raw: str) -> str:
    own_host = urlsplit(request.app.state.settings.origin).hostname
    try:
        return clean_url(raw, own_host)
    except ValueError as err:
        raise HTTPException(422, str(err))


@router.post("/links", response_model=LinkOut, status_code=201)
def create_link(body: LinkCreate, request: Request, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    state = request.app.state
    if not state.create_limiter.allow(user.id.hex()):
        raise HTTPException(429, "You're creating links too fast. Wait a minute")
    url = checked_url(request, body.url)
    expires_at = utcnow() + timedelta(days=body.expires_in_days) if body.expires_in_days else None

    if body.alias:
        try:
            alias = clean_alias(body.alias)
        except ValueError as err:
            raise HTTPException(422, str(err))
        link = Link(code=alias, target_url=url, user_id=user.id, expires_at=expires_at)
        db.add(link)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "That short name is already taken")
    else:
        for _ in range(5):  # random codes almost never collide; retry if one does
            link = Link(code=generate_code(), target_url=url, user_id=user.id, expires_at=expires_at)
            db.add(link)
            try:
                db.commit()
                break
            except IntegrityError:
                db.rollback()
        else:
            raise HTTPException(500, "Could not generate a unique code. Try again")
    return to_out(link, 0, state.settings.origin)


@router.get("/links", response_model=LinkList)
def list_links(request: Request, q: str = "", limit: int = Query(50, ge=1, le=100),
               offset: int = Query(0, ge=0), user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    where = [Link.user_id == user.id]
    if q.strip():
        like = f"%{q.strip().lower()}%"
        where.append(func.lower(Link.code).like(like) | func.lower(Link.target_url).like(like))
    # Count clicks in one grouped query instead of one query per link.
    counts = (select(Click.link_id, func.count().label("n")).group_by(Click.link_id).subquery())
    rows = db.execute(
        select(Link, func.coalesce(counts.c.n, 0))
        .outerjoin(counts, counts.c.link_id == Link.id)
        .where(*where).order_by(Link.created_at.desc(), Link.id.desc()).limit(limit).offset(offset)
    ).all()
    total = db.scalar(select(func.count()).select_from(Link).where(*where))
    origin = request.app.state.settings.origin
    return LinkList(items=[to_out(link, n, origin) for link, n in rows], total=total)


@router.get("/summary", response_model=Summary)
def summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = select(Link.id).where(Link.user_id == user.id)
    week_ago = utcnow() - timedelta(days=7)
    return Summary(
        links=db.scalar(select(func.count()).select_from(Link).where(Link.user_id == user.id)),
        clicks_total=db.scalar(select(func.count()).select_from(Click).where(Click.link_id.in_(mine))),
        clicks_7d=db.scalar(select(func.count()).select_from(Click)
                            .where(Click.link_id.in_(mine), Click.clicked_at >= week_ago)),
    )


@router.get("/links/{link_id}", response_model=LinkOut)
def get_link(link_id: int, request: Request, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    link = own_link(db, user, link_id)
    clicks = db.scalar(select(func.count()).select_from(Click).where(Click.link_id == link.id))
    return to_out(link, clicks, request.app.state.settings.origin)


@router.patch("/links/{link_id}", response_model=LinkOut)
def update_link(link_id: int, body: LinkUpdate, request: Request, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    link = own_link(db, user, link_id)
    link.target_url = checked_url(request, body.url)
    db.commit()
    request.app.state.cache.delete(link.code)  # otherwise the old destination lives on in the cache
    clicks = db.scalar(select(func.count()).select_from(Click).where(Click.link_id == link.id))
    return to_out(link, clicks, request.app.state.settings.origin)


@router.delete("/links/{link_id}", status_code=204)
def delete_link(link_id: int, request: Request, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    link = own_link(db, user, link_id)
    code = link.code
    db.delete(link)
    db.commit()
    request.app.state.cache.delete(code)


@router.get("/links/{link_id}/stats", response_model=Stats)
def link_stats(link_id: int, days: int = Query(30, ge=1, le=365), user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    link = own_link(db, user, link_id)
    today = utcnow().date()
    first_day = today - timedelta(days=days - 1)
    since = utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
    in_period = (Click.link_id == link.id, Click.clicked_at >= since)

    per_day = dict(db.execute(
        select(func.date(Click.clicked_at), func.count()).where(*in_period)
        .group_by(func.date(Click.clicked_at))
    ).all())
    per_day = {str(day): n for day, n in per_day.items()}
    # Days with no clicks have no rows, so fill them with zero for a continuous chart.
    daily = [DayCount(date=str(d), clicks=per_day.get(str(d), 0))
             for d in (first_day + timedelta(days=i) for i in range(days))]

    def top(column, label_for_null):
        rows = db.execute(
            select(column, func.count().label("n")).where(*in_period)
            .group_by(column).order_by(func.count().desc()).limit(6)
        ).all()
        return [NameCount(name=name or label_for_null, clicks=n) for name, n in rows]

    return Stats(
        total_clicks=db.scalar(select(func.count()).select_from(Click).where(Click.link_id == link.id)),
        period_clicks=sum(d.clicks for d in daily),
        daily=daily,
        referrers=top(Click.referrer, "Direct"),
        devices=top(Click.device, "unknown"),
    )
