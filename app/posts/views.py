from flask import render_template, redirect, url_for, flash, request

from app import db
from app.posts import post_bp
from app.posts.forms import PostForm, DeleteForm
from app.posts.models import Post, Tag

def get_tags(ids):
    if not ids:
        return []
    return db.session.scalars(db.select(Tag).where(Tag.id.in_(ids))).all()

@post_bp.route('/', strict_slashes=False)
def list_posts():
    stmt = db.select(Post).where(Post.is_active.is_(True)).order_by(Post.posted.desc())
    posts = db.session.scalars(stmt).all()
    return render_template('posts.html', posts=posts, title='Пости')


@post_bp.route('/<int:id>')
def detail_post(id):
    post = db.get_or_404(Post, id)
    return render_template('detail_post.html', post=post, title=post.title)

@post_bp.route('/create', methods=['GET', 'POST'])
def add_post():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(
            user_id=form.author_id.data,
            title=form.title.data,
            content=form.content.data,
            is_active=form.enabled.data,
            posted=form.publish_date.data,
            category=form.category.data
        )
        post.tags = get_tags(form.tags.data)
        db.session.add(post)
        db.session.commit()
        flash('Пост успішно створено!', 'success')
        return redirect(url_for('posts.list_posts'))
    return render_template('add_post.html', form=form, title='Новий пост')

@post_bp.route('/<int:id>/update', methods=['GET', 'POST'])
def edit_post(id):
    post = db.get_or_404(Post, id)
    form = PostForm(obj=post)

    if request.method == 'GET':
        form.publish_date.data = post.posted
        form.enabled.data = post.is_active
        form.author_id.data = post.user_id
        form.tags.data = [t.id for t in post.tags]

    if form.validate_on_submit():
        post.title = form.title.data
        post.content = form.content.data
        post.category = form.category.data
        post.posted = form.publish_date.data
        post.is_active = form.enabled.data
        post.user_id = form.author_id.data
        post.tags = get_tags(form.tags.data)
        db.session.commit()
        flash('Пост оновлено!', 'success')
        return redirect(url_for('posts.detail_post', id=post.id))

    return render_template('add_post.html', form=form, title='Редагувати пост')

@post_bp.route('/<int:id>/delete', methods=['GET', 'POST'])
def delete_post(id):
    post = db.get_or_404(Post, id)
    form = DeleteForm()
    if form.validate_on_submit():
        db.session.delete(post)
        db.session.commit()
        flash('Пост видалено.', 'success')
        return redirect(url_for('posts.list_posts'))
    return render_template('delete_confirm.html', post=post, form=form,
                           title='Видалення поста')

