import sys

from sqlalchemy import event, select
from sqlalchemy.orm import joinedload, selectinload

from app import create_app, db
from app.posts.models import Post

mode = sys.argv[1] if len(sys.argv) > 1 else 'lazy'

app = create_app()

with app.app_context():
    selects = []

    @event.listens_for(db.engine, 'before_cursor_execute')
    def count_selects(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith('SELECT'):
            selects.append(statement)

    if mode == 'lazy':
        stmt = select(Post).order_by(Post.id.desc())
    else:
        stmt = (
            select(Post)
            .options(
                joinedload(Post.user),
                selectinload(Post.tags),
            )
            .order_by(Post.id.desc())
        )

    posts = db.session.scalars(stmt).all()

    for post in posts:
        print(
            post.title,
            post.user.username,
            [tag.name for tag in post.tags],
        )

    print(f'Варіант: {mode}; дописів: {len(posts)}; SELECT: {len(selects)}')
    