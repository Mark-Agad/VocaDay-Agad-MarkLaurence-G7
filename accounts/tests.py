from django.test import TestCase
from django.urls import reverse

from .models import User


class RegistrationTests(TestCase):
    def test_valid_registration_creates_user_with_hashed_password(self):
        response = self.client.post(reverse('accounts:register'), {
            'first_name': 'Ana', 'last_name': 'Cruz', 'username': 'ana',
            'email': 'ana@example.com',
            'password1': 'Str0ngPass!2026', 'password2': 'Str0ngPass!2026',
        })
        self.assertRedirects(response, reverse('accounts:login'))
        user = User.objects.get(username='ana')
        self.assertEqual(user.role, User.MEMBER)
        self.assertNotEqual(user.password, 'Str0ngPass!2026')

    def test_invalid_registration_is_rejected(self):
        response = self.client.post(reverse('accounts:register'), {
            'first_name': 'Ana', 'last_name': 'Cruz', 'username': 'ana',
            'email': 'not-an-email',
            'password1': 'Str0ngPass!2026', 'password2': 'different',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='ana').exists())


class LoginAndAccessTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(
            username='member1', email='m1@example.com', password='Test2026!x')
        self.admin = User.objects.create_user(
            username='admin1', email='a1@example.com', password='Admin2026!x',
            role=User.ADMIN)

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(reverse('accounts:login'),
                                    {'username': 'member1', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_with_valid_credentials_succeeds(self):
        response = self.client.post(reverse('accounts:login'),
                                    {'username': 'member1', 'password': 'Test2026!x'})
        self.assertEqual(response.status_code, 302)
        self.assertIn('_auth_user_id', self.client.session)

    def test_dashboards_require_login(self):
        for name in ('accounts:member_dashboard', 'accounts:admin_dashboard',
                     'accounts:profile'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('accounts:login'), response.url)

    def test_wrong_role_dashboards_return_403(self):
        self.client.login(username='member1', password='Test2026!x')
        self.assertEqual(self.client.get(reverse('accounts:admin_dashboard')).status_code, 403)
        self.client.logout()
        self.client.login(username='admin1', password='Admin2026!x')
        self.assertEqual(self.client.get(reverse('accounts:member_dashboard')).status_code, 403)


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='member1', email='m1@example.com', password='Test2026!x')
        self.client.login(username='member1', password='Test2026!x')
        self.data = {'first_name': 'Ana', 'last_name': 'Cruz',
                     'email': 'm1@example.com', 'contact_number': '+63 912 345 6789'}

    def test_valid_profile_update_is_saved(self):
        response = self.client.post(reverse('accounts:profile_edit'), self.data)
        self.assertRedirects(response, reverse('accounts:profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.contact_number, '+63 912 345 6789')

    def test_invalid_contact_number_is_rejected(self):
        self.data['contact_number'] = 'abc123'
        response = self.client.post(reverse('accounts:profile_edit'), self.data)
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.contact_number, '')