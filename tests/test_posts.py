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

    # ---------- CREATE ----------
    def test_create_page_loads(self):
        self.assertEqual(self.client.get('/post/create').status_code, 200)

    def test_create_post_success_and_redirect(self):
        response = self.client.post('/post/create', data=self.form_data())
        self.assertEqual(response.status_code, 302)          # Post/Redirect/Get
        posts = self.all_posts()
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0].title, 'Новий пост')
        self.assertEqual(posts[0].category, 'news')
        self.assertTrue(posts[0].is_active)
        self.assertEqual(posts[0].posted, datetime(2026, 11, 12, 10, 30))
        self.assertEqual(posts[0].author, 'Anonymous')

    def test_create_flash_message(self):
        response = self.client.post('/post/create', data=self.form_data(),
                                    follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Пост успішно створено'.encode(), response.data)
        self.assertIn('Новий пост'.encode(), response.data)

    def test_create_without_enabled_makes_post_hidden(self):
        data = self.form_data()
        del data['enabled']                                   # чекбокс не відмічено
        self.client.post('/post/create', data=data)
        self.assertFalse(self.all_posts()[0].is_active)

    def test_create_author_from_session(self):
        with self.client.session_transaction() as sess:
            sess['username'] = 'admin'
        self.client.post('/post/create', data=self.form_data())
        self.assertEqual(self.all_posts()[0].author, 'admin')

    def test_create_invalid_title(self):
        for bad in ('', 'ab', 'x' * 151):
            response = self.client.post('/post/create', data=self.form_data(title=bad))
            self.assertEqual(response.status_code, 200, bad)
        self.assertEqual(self.all_posts(), [])

    def test_create_title_error_message(self):
        response = self.client.post('/post/create', data=self.form_data(title='ab'))
        self.assertIn('Заголовок має містити'.encode(), response.data)

    def test_create_invalid_category(self):
        self.client.post('/post/create', data=self.form_data(category='nope'))
        self.assertEqual(self.all_posts(), [])

    def test_create_invalid_date(self):
        self.client.post('/post/create', data=self.form_data(publish_date='not-a-date'))
        self.assertEqual(self.all_posts(), [])

 # ---------- model ----------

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

    # ---------- UPDATE ----------
    def test_update_page_is_prefilled(self):
        post_id = self.make_post(title='Old title', posted=datetime(2026, 3, 4, 5, 6))
        response = self.client.get(f'/post/{post_id}/update')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'value="Old title"', response.data)
        self.assertIn(b'2026-03-04T05:06', response.data)

    def test_update_post(self):
        post_id = self.make_post()
        response = self.client.post(
            f'/post/{post_id}/update',
            data=self.form_data(title='Updated title', category='tech'),
            follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Пост оновлено'.encode(), response.data)
        post = self.get_post(post_id)
        self.assertEqual(post.title, 'Updated title')
        self.assertEqual(post.category, 'tech')
        self.assertEqual(post.posted, datetime(2026, 11, 12, 10, 30))

    def test_update_can_hide_post(self):
        post_id = self.make_post()
        data = self.form_data()
        del data['enabled']
        self.client.post(f'/post/{post_id}/update', data=data)
        self.assertFalse(self.get_post(post_id).is_active)

    def test_update_keeps_author(self):
        post_id = self.make_post(author='Maria')
        self.client.post(f'/post/{post_id}/update', data=self.form_data())
        self.assertEqual(self.get_post(post_id).author, 'Maria')

    def test_update_invalid_data_not_saved(self):
        post_id = self.make_post(title='Keep me')
        self.client.post(f'/post/{post_id}/update', data=self.form_data(title='ab'))
        self.assertEqual(self.get_post(post_id).title, 'Keep me')

    def test_update_not_found(self):
        self.assertEqual(self.client.get('/post/999/update').status_code, 404)

    # ---------- DELETE ----------
    def test_delete_confirm_page_shows_title(self):
        post_id = self.make_post(title='Doomed post')
        response = self.client.get(f'/post/{post_id}/delete')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Doomed post', response.data)
        self.assertIsNotNone(self.get_post(post_id))     # GET нічого не видаляє

    def test_delete_post(self):
        post_id = self.make_post()
        response = self.client.post(f'/post/{post_id}/delete')
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.get_post(post_id))

    def test_delete_flash_message(self):
        post_id = self.make_post()
        response = self.client.post(f'/post/{post_id}/delete', follow_redirects=True)
        self.assertIn('Пост видалено'.encode(), response.data)

    def test_delete_not_found(self):
        self.assertEqual(self.client.post('/post/999/delete').status_code, 404)

if __name__ == '__main__':
    unittest.main()