from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse


class AuthenticationTests(TestCase):

    def setUp(self):
        self.password = 'TestPass@2026!'

        self.user = User.objects.create_user(
            username='testuser',
            password=self.password
        )

    def test_guest_home_page(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)

    def test_signup_page(self):
        response = self.client.get(reverse('signup'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, 'accounts/signup.html'
        )

    def test_valid_registration(self):
        response = self.client.post(reverse('signup'), {
            'username': 'newuser',
            'password1': self.password,
            'password2': self.password
        })

        self.assertRedirects(response, reverse('login'))

        self.assertTrue(
            User.objects.filter(username='newuser').exists()
        )

    def test_duplicate_username(self):
        response = self.client.post(reverse('signup'), {
            'username': 'testuser',
            'password1': self.password,
            'password2': self.password
        })

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context['form'].has_error('username')
        )

        self.assertEqual(
            User.objects.filter(username='testuser').count(),
            1
        )

    def test_password_mismatch(self):
        response = self.client.post(reverse('signup'), {
            'username': 'newuser',
            'password1': self.password,
            'password2': 'DifferentPass@2026!'
        })

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context['form'].has_error('password2')
        )

        self.assertFalse(
            User.objects.filter(username='newuser').exists()
        )

    def test_password_hashing(self):
        self.client.post(reverse('signup'), {
            'username': 'newuser',
            'password1': self.password,
            'password2': self.password
        })

        user = User.objects.get(username='newuser')

        self.assertNotEqual(user.password, self.password)
        self.assertTrue(user.check_password(self.password))

    def test_login_page(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, 'accounts/login.html'
        )

    def test_valid_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': self.password
        })

        self.assertRedirects(response, reverse('home'))

        self.assertEqual(
            self.client.session.get('_auth_user_id'),
            str(self.user.pk)
        )

    def test_invalid_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'WrongPassword'
        })

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context['form'].non_field_errors()
        )

        self.assertNotIn(
            '_auth_user_id', self.client.session
        )

    def test_authenticated_navigation(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('home'))

        self.assertContains(response, 'Welcome, testuser')
        self.assertContains(response, 'action="/logout/"')
        self.assertNotContains(response, 'href="/login/"')
        self.assertNotContains(response, 'href="/signup/"')

    def test_guest_navigation(self):
        response = self.client.get(reverse('home'))

        self.assertContains(response, 'href="/login/"')
        self.assertContains(response, 'href="/signup/"')
        self.assertNotContains(response, 'action="/logout/"')

    def test_valid_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('login'))

        self.assertNotIn(
            '_auth_user_id', self.client.session
        )

        response = self.client.get(reverse('home'))

        self.assertFalse(
            response.wsgi_request.user.is_authenticated
        )

        self.assertTrue(
            User.objects.filter(pk=self.user.pk).exists()
        )

    def test_logout_get_request(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 405)

        self.assertIn(
            '_auth_user_id', self.client.session
        )

    def test_logout_without_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        response = client.post(reverse('logout'))

        self.assertEqual(response.status_code, 403)

        self.assertIn('_auth_user_id', client.session)

    def test_logout_with_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)
        client.get(reverse('home'))

        token = client.cookies['csrftoken'].value

        response = client.post(reverse('logout'), {
            'csrfmiddlewaretoken': token
        })

        self.assertRedirects(response, reverse('login'))
        self.assertNotIn('_auth_user_id', client.session)