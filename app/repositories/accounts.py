from sqlalchemy import text


async def seed(db, username, password_hash, admin):
    await db.execute(
        text("""
        INSERT INTO users (username, password_hash, is_admin)
        VALUES (:name, :hashed, :admin) ON CONFLICT (username) DO NOTHING
    """),
        {"name": username, "hashed": password_hash, "admin": admin},
    )


async def find(db, username):
    result = await db.execute(
        text("SELECT id, password_hash FROM users WHERE username=:name"), {"name": username}
    )
    return result.mappings().one_or_none()


async def save_token(db, user_id, digest):
    await db.execute(
        text("INSERT INTO tokens (user_id, digest) VALUES (:user, :digest)"),
        {"user": user_id, "digest": digest},
    )


async def by_token(db, digest):
    result = await db.execute(
        text("""
        SELECT u.id, u.is_admin FROM users u JOIN tokens t ON t.user_id=u.id
        WHERE t.digest=:digest AND t.expires_at > now()
    """),
        {"digest": digest},
    )
    return result.mappings().one_or_none()


async def lock_user(db, user_id):
    await db.execute(text("SELECT id FROM users WHERE id=:uid FOR UPDATE"), {"uid": user_id})


async def purge_tokens(db):
    await db.execute(text("DELETE FROM tokens WHERE expires_at <= now()"))
