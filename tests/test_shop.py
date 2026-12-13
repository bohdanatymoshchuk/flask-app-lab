import unittest
from datetime import datetime, timedelta

from app import create_app, db, mail
from app.products.models import Category, Product
from app.products.services import get_related_products
from app.shop.mail import send_status_change
from app.shop.models import Order, OrderItem, PromoCode
from app.users.models import User


class ShopTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app('testing')
        self.app.config['PRODUCTS_PER_PAGE'] = 3
        with self.app.app_context():
            db.create_all()
            db.session.add_all([
                Category(name='Laptops'),
                Category(name='Books'),
                User(username='buyer', email='buyer@gmail.com',
                     password=User.hash_password('secret123')),
                User(username='other', email='other@gmail.com',
                     password=User.hash_password('secret123')),
                User(username='boss', email='boss@gmail.com',
                     password=User.hash_password('secret123'), role='admin'),
            ])
            db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    # ---------- допоміжні методи ----------
    def add_product(self, name='Laptop', price=100.0, quantity=10,
                    category='Laptops', active=True):
        with self.app.app_context():
            cat = db.session.scalar(db.select(Category).where(Category.name == category))
            product = Product(name=name, description='<p>Test</p>', price=price,
                              quantity=quantity, category=cat, is_active=active)
            db.session.add(product)
            db.session.commit()
            return product.id

    def get_product(self, product_id):
        with self.app.app_context():
            return db.session.get(Product, product_id)

    def login(self, email='buyer@gmail.com'):
        return self.client.post('/users/login',
                                data={'email': email, 'password': 'secret123'},
                                follow_redirects=True)

    def add_to_cart(self, product_id, quantity=1):
        return self.client.post(f'/api/cart/add/{product_id}', json={'quantity': quantity})

    @staticmethod
    def checkout_data(**override):
        data = {'full_name': 'Ivan Petrenko', 'phone': '+380991234567',
                'address': 'Kyiv, Main street 1', 'comment': ''}
        data.update(override)
        return data

    def make_promo(self, **override):
        data = {'code': 'SALE10', 'discount_type': 'percent', 'value': 10.0}
        data.update(override)
        with self.app.app_context():
            db.session.add(PromoCode(**data))
            db.session.commit()

    def make_order_for(self, email, total=100.0, status='new', product_id=None, qty=1):
        with self.app.app_context():
            user = db.session.scalar(db.select(User).where(User.email == email))
            order = Order(user_id=user.id, status=status, subtotal=total, discount=0.0,
                          total=total, full_name='Name Surname', phone='+380991234567',
                          address='Address 12')
            if product_id:
                order.items = [OrderItem(product_id=product_id, product_name='Item',
                                         unit_price=total, quantity=qty)]
            db.session.add(order)
            db.session.commit()
            return order.id

    def order_info(self):
        with self.app.app_context():
            order = db.session.scalars(db.select(Order)).first()
            if order is None:
                return None
            return {
                'id': order.id, 'status': order.status, 'total': order.total,
                'discount': order.discount,
                'items': [(i.product_name, i.quantity, i.unit_price) for i in order.items],
            }

    # ---------- каталог ----------
    def test_catalog_pagination(self):
        for i in range(1, 5):
            self.add_product(name=f'Item {i}')
        page1 = self.client.get('/product/')
        page2 = self.client.get('/product/?page=2')
        self.assertEqual(page1.status_code, 200)
        self.assertIn(b'Item 4', page1.data)
        self.assertNotIn(b'Item 1', page1.data)
        self.assertIn(b'Item 1', page2.data)

    def test_catalog_search(self):
        self.add_product(name='Alpha laptop')
        self.add_product(name='Beta phone')
        response = self.client.get('/product/?q=laptop')
        self.assertIn(b'Alpha laptop', response.data)
        self.assertNotIn(b'Beta phone', response.data)

    def test_catalog_search_cyrillic_any_case(self):
        self.add_product(name='Ноутбук Тест')
        response = self.client.get('/product/', query_string={'q': 'ноутбук'})
        self.assertIn('Ноутбук Тест'.encode(), response.data)

    def test_catalog_filter_by_category(self):
        self.add_product(name='Laptop A', category='Laptops')
        self.add_product(name='Novel B', category='Books')
        with self.app.app_context():
            books_id = db.session.scalar(db.select(Category.id).where(Category.name == 'Books'))
        response = self.client.get(f'/product/?category={books_id}')
        self.assertIn(b'Novel B', response.data)
        self.assertNotIn(b'Laptop A', response.data)

    def test_catalog_sort_and_price_filter(self):
        self.add_product(name='Mid item', price=50)
        self.add_product(name='Cheap item', price=10)
        self.add_product(name='Pricey item', price=99)
        asc = self.client.get('/product/?sort=price_asc').data
        self.assertLess(asc.index(b'Cheap item'), asc.index(b'Mid item'))
        self.assertLess(asc.index(b'Mid item'), asc.index(b'Pricey item'))
        desc = self.client.get('/product/?sort=price_desc').data
        self.assertLess(desc.index(b'Pricey item'), desc.index(b'Cheap item'))
        filtered = self.client.get('/product/?min_price=40').data
        self.assertNotIn(b'Cheap item', filtered)
        self.assertIn(b'Mid item', filtered)

    def test_catalog_in_stock_filter(self):
        self.add_product(name='Available one', quantity=5)
        self.add_product(name='Sold out one', quantity=0)
        self.assertIn(b'Sold out one', self.client.get('/product/').data)
        only = self.client.get('/product/?in_stock=1').data
        self.assertIn(b'Available one', only)
        self.assertNotIn(b'Sold out one', only)

    def test_inactive_product_hidden(self):
        pid = self.add_product(name='Hidden item', active=False)
        self.assertNotIn(b'Hidden item', self.client.get('/product/').data)
        self.assertEqual(self.client.get(f'/product/{pid}').status_code, 404)

    # ---------- сторінка товару, залишки, супутні ----------
    def test_detail_stock_labels(self):
        plenty = self.add_product(name='Plenty', quantity=10)
        few = self.add_product(name='Few', quantity=2)
        gone = self.add_product(name='Gone', quantity=0)
        self.assertIn('В наявності'.encode(), self.client.get(f'/product/{plenty}').data)
        self.assertIn('Залишилось 2'.encode(), self.client.get(f'/product/{few}').data)
        self.assertIn('Немає в наявності'.encode(), self.client.get(f'/product/{gone}').data)

    def test_detail_not_found(self):
        self.assertEqual(self.client.get('/product/999').status_code, 404)

    def test_related_products_bought_together_first(self):
        main = self.add_product(name='Main item', category='Laptops')
        same_cat = self.add_product(name='Same category', category='Laptops')
        together = self.add_product(name='Bought together', category='Books')
        order_id = self.make_order_for('buyer@gmail.com', product_id=main)
        with self.app.app_context():
            db.session.add(OrderItem(order_id=order_id, product_id=together,
                                     product_name='Bought together', unit_price=100.0, quantity=1))
            db.session.commit()
            related = get_related_products(db.session.get(Product, main))
            self.assertEqual([p.id for p in related], [together, same_cat])

    # ---------- кошик ----------
    def test_add_to_cart_api(self):
        pid = self.add_product(quantity=5)
        response = self.add_to_cart(pid, 2)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['cart_count'], 2)

    def test_cannot_add_more_than_stock(self):
        pid = self.add_product(quantity=3)
        self.assertEqual(self.add_to_cart(pid, 2).status_code, 200)
        response = self.add_to_cart(pid, 2)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()['cart_count'], 2)

    def test_cannot_add_out_of_stock_product(self):
        pid = self.add_product(quantity=0)
        self.assertEqual(self.add_to_cart(pid).status_code, 409)

    def test_cart_page_shows_totals(self):
        pid = self.add_product(name='Cart item', price=100, quantity=10)
        self.add_to_cart(pid, 2)
        response = self.client.get('/cart')
        self.assertIn(b'Cart item', response.data)
        self.assertIn(b'200.00', response.data)

    def test_update_and_remove_cart_item(self):
        pid = self.add_product(price=100, quantity=10)
        self.add_to_cart(pid, 1)
        response = self.client.post(f'/cart/update/{pid}', data={'quantity': 3},
                                    follow_redirects=True)
        self.assertIn(b'300.00', response.data)
        response = self.client.post(f'/cart/remove/{pid}', follow_redirects=True)
        self.assertIn('Кошик порожній'.encode(), response.data)

    # ---------- промокоди ----------
    def test_promo_percent_applied(self):
        self.make_promo()
        pid = self.add_product(price=100, quantity=10)
        self.add_to_cart(pid, 2)
        response = self.client.post('/cart/promo', data={'code': 'sale10'},
                                    follow_redirects=True)
        self.assertIn('застосовано'.encode(), response.data)
        self.assertIn(b'180.00', response.data)

    def test_promo_unknown_code(self):
        pid = self.add_product()
        self.add_to_cart(pid)
        response = self.client.post('/cart/promo', data={'code': 'NOPE'}, follow_redirects=True)
        self.assertIn('не існує'.encode(), response.data)

    def test_promo_minimum_order(self):
        self.make_promo(code='BIG', discount_type='fixed', value=50.0, min_order_total=500.0)
        pid = self.add_product(price=100)
        self.add_to_cart(pid)
        response = self.client.post('/cart/promo', data={'code': 'BIG'}, follow_redirects=True)
        self.assertIn('Мінімальна сума'.encode(), response.data)

    def test_promo_expired(self):
        self.make_promo(code='OLD', valid_until=datetime.utcnow() - timedelta(days=1))
        pid = self.add_product()
        self.add_to_cart(pid)
        response = self.client.post('/cart/promo', data={'code': 'OLD'}, follow_redirects=True)
        self.assertIn('Термін дії'.encode(), response.data)

    def test_promo_usage_limit(self):
        self.make_promo(code='ONCE', max_uses=1, used_count=1)
        pid = self.add_product()
        self.add_to_cart(pid)
        response = self.client.post('/cart/promo', data={'code': 'ONCE'}, follow_redirects=True)
        self.assertIn('Ліміт використань'.encode(), response.data)

    def test_fixed_discount_never_exceeds_total(self):
        promo = PromoCode(code='FIX', discount_type='fixed', value=500.0)
        self.assertEqual(promo.discount_for(100.0), 100.0)

    # ---------- оформлення замовлення ----------
    def test_checkout_requires_login(self):
        pid = self.add_product()
        self.add_to_cart(pid)
        response = self.client.get('/checkout')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login', response.headers['Location'])

    def test_checkout_empty_cart_redirects_to_catalog(self):
        self.login()
        response = self.client.get('/checkout')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/product', response.headers['Location'])

    def test_checkout_creates_order_reduces_stock_sends_email(self):
        pid = self.add_product(name='Buy me', price=100, quantity=10)
        self.login()
        self.add_to_cart(pid, 2)
        with mail.record_messages() as outbox:
            response = self.client.post('/checkout', data=self.checkout_data())
        self.assertEqual(response.status_code, 302)
        info = self.order_info()
        self.assertEqual(info['total'], 200.0)
        self.assertEqual(info['items'], [('Buy me', 2, 100.0)])
        self.assertEqual(self.get_product(pid).quantity, 8)
        self.assertEqual(len(outbox), 1)
        self.assertEqual(outbox[0].recipients, ['buyer@gmail.com'])
        self.assertIn('Замовлення', outbox[0].subject)
        self.assertIn('Кошик порожній'.encode(), self.client.get('/cart').data)

    def test_checkout_with_promo_counts_usage(self):
        self.make_promo()
        pid = self.add_product(price=100, quantity=10)
        self.login()
        self.add_to_cart(pid, 2)
        self.client.post('/cart/promo', data={'code': 'SALE10'})
        self.client.post('/checkout', data=self.checkout_data())
        info = self.order_info()
        self.assertEqual(info['discount'], 20.0)
        self.assertEqual(info['total'], 180.0)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(PromoCode.used_count)), 1)

    def test_checkout_fails_when_stock_changed(self):
        pid = self.add_product(quantity=5)
        self.login()
        self.add_to_cart(pid, 2)
        with self.app.app_context():
            db.session.get(Product, pid).quantity = 1
            db.session.commit()
        response = self.client.post('/checkout', data=self.checkout_data(),
                                    follow_redirects=True)
        self.assertIn('Недостатньо'.encode(), response.data)
        self.assertIsNone(self.order_info())
        self.assertEqual(self.get_product(pid).quantity, 1)

    def test_checkout_invalid_phone(self):
        pid = self.add_product()
        self.login()
        self.add_to_cart(pid)
        response = self.client.post('/checkout', data=self.checkout_data(phone='12345'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.order_info())

    # ---------- історія та скасування ----------
    def test_history_shows_only_own_orders(self):
        self.make_order_for('buyer@gmail.com', total=111.11)
        self.make_order_for('other@gmail.com', total=777.77)
        self.login()
        response = self.client.get('/orders')
        self.assertIn(b'111.11', response.data)
        self.assertNotIn(b'777.77', response.data)

    def test_foreign_order_forbidden_for_customer_allowed_for_admin(self):
        order_id = self.make_order_for('other@gmail.com')
        self.login()
        self.assertEqual(self.client.get(f'/orders/{order_id}').status_code, 403)
        admin_client = self.app.test_client()
        admin_client.post('/users/login', data={'email': 'boss@gmail.com', 'password': 'secret123'})
        self.assertEqual(admin_client.get(f'/orders/{order_id}').status_code, 200)

    def test_cancel_order_restores_stock(self):
        pid = self.add_product(quantity=8)
        order_id = self.make_order_for('buyer@gmail.com', product_id=pid, qty=2)
        self.login()
        self.client.post(f'/orders/{order_id}/cancel')
        self.assertEqual(self.get_product(pid).quantity, 10)
        with self.app.app_context():
            self.assertEqual(db.session.get(Order, order_id).status, 'cancelled')

    def test_cannot_cancel_shipped_or_foreign_order(self):
        pid = self.add_product(quantity=8)
        shipped = self.make_order_for('buyer@gmail.com', status='shipped', product_id=pid, qty=2)
        foreign = self.make_order_for('other@gmail.com', product_id=pid, qty=2)
        self.login()
        self.client.post(f'/orders/{shipped}/cancel')
        self.assertEqual(self.client.post(f'/orders/{foreign}/cancel').status_code, 403)
        self.assertEqual(self.get_product(pid).quantity, 8)

    def test_status_change_email(self):
        order_id = self.make_order_for('buyer@gmail.com')
        with self.app.app_context(), mail.record_messages() as outbox:
            order = db.session.get(Order, order_id)
            order.status = 'shipped'
            send_status_change(order)
        self.assertEqual(len(outbox), 1)
        self.assertIn('Відправлено', outbox[0].subject)

    # ---------- wishlist ----------
    def test_wishlist_toggle_requires_login(self):
        pid = self.add_product()
        response = self.client.post(f'/api/wishlist/toggle/{pid}')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()['error'], 'login_required')

    def test_wishlist_toggle_and_page(self):
        pid = self.add_product(name='Wished item')
        self.login()
        first = self.client.post(f'/api/wishlist/toggle/{pid}').get_json()
        self.assertTrue(first['active'])
        self.assertEqual(first['count'], 1)
        self.assertIn(b'Wished item', self.client.get('/wishlist').data)
        second = self.client.post(f'/api/wishlist/toggle/{pid}').get_json()
        self.assertFalse(second['active'])
        self.assertEqual(second['count'], 0)

    def test_wishlist_page_requires_login(self):
        self.assertEqual(self.client.get('/wishlist').status_code, 302)

    # ---------- права доступу та керування товарами ----------
    def test_product_admin_pages_forbidden_for_customer(self):
        self.login()
        for url in ('/product/add', '/product/manage'):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_product_admin_pages_redirect_anonymous(self):
        self.assertEqual(self.client.get('/product/add').status_code, 302)

    def test_admin_creates_product_and_html_is_sanitized(self):
        self.login('boss@gmail.com')
        data = {'name': 'New product', 'description': '<p>Good</p><script>alert(1)</script>',
                'price': '10.50', 'quantity': '5', 'category': '0', 'is_active': 'y'}
        response = self.client.post('/product/add', data=data)
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            product = db.session.scalar(db.select(Product).where(Product.name == 'New product'))
            self.assertEqual(product.quantity, 5)
            self.assertEqual(product.price, 10.5)
            self.assertNotIn('<script>', product.description)
            self.assertIn('<p>Good</p>', product.description)

    def test_delete_product_used_in_order_is_archived(self):
        pid = self.add_product(name='Used item')
        self.make_order_for('buyer@gmail.com', product_id=pid)
        self.login('boss@gmail.com')
        self.client.post(f'/product/{pid}/delete')
        product = self.get_product(pid)
        self.assertIsNotNone(product)
        self.assertFalse(product.is_active)

    def test_delete_unused_product_is_removed(self):
        pid = self.add_product(name='Unused item')
        self.login('boss@gmail.com')
        self.client.post(f'/product/{pid}/delete')
        self.assertIsNone(self.get_product(pid))

    def test_flask_admin_requires_admin_role(self):
        self.assertEqual(self.client.get('/admin/').status_code, 302)
        self.login()
        self.assertEqual(self.client.get('/admin/').status_code, 403)

    def test_flask_admin_available_for_admin(self):
        self.login('boss@gmail.com')
        self.assertEqual(self.client.get('/admin/').status_code, 200)

    # ---------- REST API та CSRF ----------
    def test_api_products_list(self):
        for i in range(1, 5):
            self.add_product(name=f'Api item {i}')
        data = self.client.get('/api/products?per_page=2').get_json()
        self.assertEqual(len(data['items']), 2)
        self.assertEqual(data['total'], 4)
        self.assertEqual(data['pages'], 2)

    def test_api_product_detail_and_not_found(self):
        pid = self.add_product(name='Api single')
        self.assertEqual(self.client.get(f'/api/products/{pid}').get_json()['name'], 'Api single')
        self.assertEqual(self.client.get('/api/products/999').status_code, 404)

    def test_cart_api_rejects_missing_csrf_token(self):
        self.app.config['WTF_CSRF_ENABLED'] = True
        pid = self.add_product()
        response = self.client.post(f'/api/cart/add/{pid}', json={'quantity': 1})
        self.assertEqual(response.status_code, 400)


if __name__ == '__main__':
    unittest.main()