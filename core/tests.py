from django.test import TestCase
from django.urls import reverse

from .dashboard_data import SECTION_META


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

    def test_unified_auth_page_renders_and_redirects_to_dashboard(self):
        login_res = self.client.get(reverse('core:auth'))
        self.assertEqual(login_res.status_code, 200)
        self.assertContains(login_res, 'Entrar na sua conta')
        self.assertContains(login_res, 'Criar conta na BUITY')

        post_res = self.client.post(
            reverse('core:auth'),
            {'action': 'login', 'email': 'operador@buityoficial.com', 'password': 'demo'},
        )
        self.assertRedirects(post_res, reverse('core:dashboard'))
        self.assertEqual(self.client.session['auth_user']['email'], 'operador@buityoficial.com')

    def test_dashboard_all_13_sections_render(self):
        default_res = self.client.get(reverse('core:dashboard'))
        self.assertEqual(default_res.status_code, 200)
        self.assertContains(default_res, 'PAINEL DE GESTÃO')

        for slug, meta in SECTION_META.items():
            res = self.client.get(reverse('core:dashboard_section', args=[slug]))
            self.assertEqual(res.status_code, 200, msg=f'Failed on section {slug}')
            self.assertContains(res, meta['title'])

    def test_dashboard_global_search(self):
        res = self.client.get(reverse('core:dashboard_section', args=['pesquisa']) + '?q=Atlas')
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Atlas Logística')
        self.assertGreater(res.context['search_results']['total'], 0)

    def test_logout_clears_auth_user(self):
        self.client.post(reverse('core:auth'), {'email': 'teste@buityoficial.com', 'password': '123'})
        res = self.client.get(reverse('core:logout'))
        self.assertRedirects(res, reverse('core:auth'))
        self.assertNotIn('auth_user', self.client.session)

    def test_health_returns_json_ok(self):
        response = self.client.get(reverse('core:health'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
