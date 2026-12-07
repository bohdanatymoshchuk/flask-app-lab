import unittest

from app import create_app, db, bcrypt
from app.users.models import User


class AuthTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app('testing')
        with self.app.app_context():
            db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    @staticmethod
    def reg_data(**override):
        data = {'username': 'tester', 'email': 'tester@gmail.com',
                'password': 'secret123', 'confirm_password': 'secret123'}
        data.update(override)
        return data

    def register(self, **override):
        return self.client.post('/users/register', data=self.reg_data(**override),
                                follow_redirects=True)

    def create_user(self, username='tester', email='tester@gmail.com', password='secret123'):
        with self.app.app_context():
            user = User(username=username, email=email,
                        password=User.hash_password(password))
            db.session.add(user)
            db.session.commit()

    def login(self, email='tester@gmail.com', password='secret123'):
        return self.client.post('/users/login',
                                data={'email': email, 'password': password},
                                follow_redirects=True)

    def all_users(self):
        with self.app.app_context():
            return db.session.scalars(db.select(User)).all()

    
    def test_register_page_loads(self):
        response = self.client.get('/users/register')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Confirm Password', response.data)

    def test_login_page_loads(self):
        response = self.client.get('/users/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Remember Me', response.data)

   
    def test_register_saves_user_with_hashed_password(self):
        response = self.register()
        self.assertEqual(response.status_code, 200)
        users = self.all_users()
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0].username, 'tester')
        self.assertEqual(users[0].email, 'tester@gmail.com')
        self.assertNotEqual(users[0].password, 'secret123')
        self.assertTrue(users[0].password.startswith('$2b$'))
        self.assertTrue(bcrypt.check_password_hash(users[0].password, 'secret123'))

    def test_register_redirects_to_login_with_flash(self):
        response = self.client.post('/users/register', data=self.reg_data())
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login', response.headers['Location'])
        response = self.register(username='other', email='other@gmail.com')
        self.assertIn('Акаунт створено'.encode(), response.data)

    def test_register_duplicate_email(self):
        self.create_user()
        response = self.register(username='another')
        self.assertIn('вже існує'.encode(), response.data)
        self.assertEqual(len(self.all_users()), 1)

    def test_register_duplicate_username(self):
        self.create_user()
        response = self.register(email='another@gmail.com')
        self.assertIn('вже зайнятий'.encode(), response.data)
        self.assertEqual(len(self.all_users()), 1)

    def test_register_invalid_data_not_saved(self):
        bad_cases = [
            {'email': 'not-an-email'},
            {'username': 'ab'},
            {'username': '1abc'},
            {'password': '123', 'confirm_password': '123'},
            {'confirm_password': 'different'},
        ]
        for override in bad_cases:
            self.register(**override)
        self.assertEqual(self.all_users(), [])

   
    def test_login_success(self):
        self.create_user()
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertIn('Ви успішно увійшли'.encode(), response.data)
        self.assertIn(b'tester@gmail.com', response.data)
        self.assertEqual(self.client.get('/users/account').status_code, 200)

    def test_login_wrong_password(self):
        self.create_user()
        response = self.login(password='wrong')
        self.assertIn('Невірний email або пароль'.encode(), response.data)
        self.assertEqual(self.client.get('/users/account').status_code, 302)

    def test_login_unknown_user(self):
        response = self.login(email='nobody@gmail.com')
        self.assertIn('Невірний email або пароль'.encode(), response.data)

    def test_logout(self):
        self.create_user()
        self.login()
        response = self.client.get('/users/logout', follow_redirects=True)
        self.assertIn('Ви вийшли'.encode(), response.data)
        self.assertEqual(self.client.get('/users/account').status_code, 302)

   
    def test_account_requires_login(self):
        response = self.client.get('/users/account')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login', response.headers['Location'])

    def test_users_list_requires_login(self):
        response = self.client.get('/users/list')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login', response.headers['Location'])

    def test_users_list_shows_count_for_authenticated(self):
        self.create_user()
        self.login()
        response = self.client.get('/users/list')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Users List (1)', response.data)

    def test_authenticated_user_redirected_from_login_and_register(self):
        self.create_user()
        self.login()
        for url in ('/users/login', '/users/register'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn('/users/account', response.headers['Location'])

    def test_menu_changes_after_login(self):
        before = self.client.get('/users/login')
        self.assertIn('Реєстрація'.encode(), before.data)
        self.assertNotIn('Вихід'.encode(), before.data)
        self.create_user()
        self.login()
        after = self.client.get('/users/account')
        self.assertIn('Вихід'.encode(), after.data)
        self.assertNotIn('Реєстрація'.encode(), after.data)


    def test_check_password_method(self):
        self.create_user()
        user = self.all_users()[0]
        self.assertTrue(user.check_password('secret123'))
        self.assertFalse(user.check_password('wrong'))

    def test_check_password_with_plain_password_in_db(self):
        legacy = User(username='legacy', email='legacy@gmail.com', password='plain')
        self.assertFalse(legacy.check_password('plain'))       

if __name__ == '__main__':
    unittest.main()