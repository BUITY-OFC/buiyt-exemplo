from django.test import TestCase
from django.urls import reverse


class CoreViewsTests(TestCase):
    def test_home_creates_and_updates_session(self):
        first_response = self.client.get(reverse('core:home'))
        self.assertEqual(first_response.status_code, 200)
        self.assertContains(first_response, 'BUITY')

        session = self.client.session
        self.assertIsNotNone(session.session_key)
        self.assertIn('visitor_id', session)
        self.assertIn('started_at', session)
        self.assertEqual(session['visits'], 1)
        self.assertIn('sessionid', first_response.cookies)

        second_response = self.client.get(reverse('core:home'))
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(self.client.session['visits'], 2)

    def test_home_recovers_from_stale_session_cookie(self):
        self.client.cookies['sessionid'] = 'stale-nonexistent-session-key'
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(self.client.session.session_key)
        self.assertNotEqual(self.client.session.session_key, 'stale-nonexistent-session-key')
        self.assertEqual(self.client.session['visits'], 1)

    def test_unified_auth_page_renders_both_modes(self):
        login_res = self.client.get(reverse('core:auth'))
        self.assertEqual(login_res.status_code, 200)
        self.assertContains(login_res, 'Entrar na sua conta')
        self.assertContains(login_res, 'Criar conta na BUITY')

        reg_res = self.client.get(reverse('core:auth') + '?modo=cadastro')
        self.assertEqual(reg_res.status_code, 200)
        self.assertEqual(reg_res.context['active_tab'], 'cadastro')

    def test_health_returns_json_ok(self):
        response = self.client.get(reverse('core:health'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
