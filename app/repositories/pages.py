from sqlalchemy import text


async def page(db, query, params, order, limit, offset):
    limit = min(limit, 100)
    total = await db.scalar(text(f"SELECT count(*) FROM ({query}) AS filtered"), params)
    result = await db.execute(
        text(f"{query} ORDER BY {order} LIMIT :limit OFFSET :offset"),
        dict(params, limit=limit, offset=offset),
    )
    return {
        "data": result.mappings().all(),
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
        },
    }
