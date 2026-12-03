import unittest
from datetime import datetime

from app import create_app, db
from app.posts.models import Post


class PostsTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app('testing')
        with self.app.app_context():
            db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def make_post(self, **override):
        data = {'title': 'Test post', 'content': 'Some test content',
                'category': 'news', 'author': 'Anonymous', 'is_active': True}
        data.update(override)
        with self.app.app_context():
            post = Post(**data)
            db.session.add(post)
            db.session.commit()
            return post.id

    def get_post(self, post_id):
        with self.app.app_context():
            return db.session.get(Post, post_id)

    def all_posts(self):
        with self.app.app_context():
            return db.session.scalars(db.select(Post)).all()

    @staticmethod
    def form_data(**override):
        data = {'title': 'Новий пост',
                'content': 'Текст нового поста для перевірки',
                'publish_date': '2026-11-12T10:30',
                'category': 'news',
                'enabled': 'y'}
        data.update(override)
        return data

    def test_list_empty(self):
        self.assertEqual(self.client.get('/post').status_code, 200)

    def test_list_shows_only_active_posts(self):
        self.make_post(title='Visible post')
        self.make_post(title='Hidden post', is_active=False)
        response = self.client.get('/post')
        self.assertIn(b'Visible post', response.data)
        self.assertNotIn(b'Hidden post', response.data)

    def test_list_is_ordered_by_date_desc(self):
        self.make_post(title='Older post', posted=datetime(2026, 1, 1))
        self.make_post(title='Newer post', posted=datetime(2026, 6, 1))
        html = self.client.get('/post').data
        self.assertLess(html.index(b'Newer post'), html.index(b'Older post'))

    def test_detail_page(self):
        post_id = self.make_post(title='Detail post', author='Maria')
        response = self.client.get(f'/post/{post_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Detail post', response.data)
        self.assertIn(b'Maria', response.data)

    def test_detail_not_found(self):
        response = self.client.get('/post/999')
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'404', response.data)

    def test_unknown_url_returns_404(self):
        self.assertEqual(self.client.get('/no-such-page').status_code, 404)

    def test_model_defaults(self):
        with self.app.app_context():
            post = Post(title='T', content='C')
            db.session.add(post)
            db.session.commit()
            self.assertTrue(post.is_active)
            self.assertEqual(post.author, 'Anonymous')
            self.assertEqual(post.category, 'other')
            self.assertIsNotNone(post.posted)

    def test_model_repr(self):
        with self.app.app_context():
            post = Post(title='Repr title', content='C')
            self.assertIn('Repr title', repr(post))


if __name__ == '__main__':
    unittest.main()