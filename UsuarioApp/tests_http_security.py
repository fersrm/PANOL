import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.staticfiles.views import serve
from django.http import HttpResponse, HttpResponseNotModified
from django.test import Client, TestCase, override_settings
from django.urls import path, reverse

from core.urls import urlpatterns as app_urls
from UsuarioApp.models import Position, Profile

CSP_HEADER = "Content-Security-Policy"
REPORT_HEADER = "Content-Security-Policy-Report-Only"
PUBLIC_CACHE = "public, max-age=86400, s-maxage=3600, immutable"


def cacheable_response(request, content_type, vary="Accept-Encoding"):
    return HttpResponse(
        "Respuesta sintética",
        content_type=content_type,
        headers={
            "Cache-Control": PUBLIC_CACHE,
            "Expires": "Fri, 01 Jan 2100 00:00:00 GMT",
            "Vary": vary,
        },
    )


def public_asset(request, status):
    if status == 304:
        response = HttpResponseNotModified()
    elif status == 206:
        response = HttpResponse(
            b"const",
            content_type="text/javascript",
            status=206,
            headers={"Content-Range": "bytes 0-4/50"},
        )
    else:
        response = serve(request, "js/interfaz.js", insecure=True)
    response["Cache-Control"] = PUBLIC_CACHE
    return response


def nonce_response(request):
    return HttpResponse(str(request.csp_nonce), content_type="text/plain")


def non_html_redirect(request):
    return HttpResponse(
        status=302,
        content_type="text/plain",
        headers={"Location": reverse("account_login")},
    )


def failing_response(request):
    raise RuntimeError("Error simulado de aplicación")


urlpatterns = [
    *app_urls,
    path("prueba-csp/error/", failing_response),
    path("prueba-csp/nonce/", nonce_response),
    path("prueba-csp/json/", cacheable_response, {"content_type": "application/json"}),
    path(
        "prueba-csp/xhtml/",
        cacheable_response,
        {"content_type": "Application/XHTML+XML; charset=utf-8", "vary": "*"},
    ),
    path(
        "panol/prueba-csp/pdf/", cacheable_response, {"content_type": "application/pdf"}
    ),
    path("panol/prueba-csp/csv/", cacheable_response, {"content_type": "text/csv"}),
    path("panol/prueba-csp/redirect/", non_html_redirect),
    path(
        "media/prueba-csp/avatar.webp",
        cacheable_response,
        {"content_type": "image/webp"},
    ),
    path("static/prueba-csp/html/", cacheable_response, {"content_type": "text/html"}),
    path("static/prueba-csp/<int:status>/interfaz.js", public_asset),
]


@override_settings(ROOT_URLCONF=__name__)
class HttpSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_user("admin-csp")
        admin_position = Position.objects.create(
            user_position="Admin de prueba", permission_code="ADMIN"
        )
        Profile.objects.create(user_FK=cls.admin, position_FK=admin_position)
        cls.without_profile = User.objects.create_user("sin-perfil-csp")
        cls.restricted = User.objects.create_user("solicitante-csp")
        requester_position = Position.objects.create(
            user_position="Solicitante de prueba", permission_code="RESTRICTED"
        )
        Profile.objects.create(user_FK=cls.restricted, position_FK=requester_position)

    def assert_private(self, response):
        self.assertEqual(
            set(response["Cache-Control"].split(", ")),
            {"max-age=0", "no-cache", "no-store", "must-revalidate", "private"},
        )
        self.assertNotEqual(response["Expires"], "Fri, 01 Jan 2100 00:00:00 GMT")
        self.assertIn("Cookie", response["Vary"].split(", "))

    def assert_policy(self, policy):
        directives = {
            fields[0]: fields[1:]
            for directive in policy.split(";")
            if (fields := directive.split())
        }
        self.assertEqual(directives["script-src-attr"], ["'none'"])
        self.assertEqual(directives["style-src-attr"], ["'none'"])
        self.assertEqual(directives["object-src"], ["'none'"])
        self.assertEqual(directives["frame-ancestors"], ["'none'"])
        self.assertEqual(directives["img-src"], ["'self'", "data:"])
        self.assertIn("'self'", directives["script-src"])
        self.assertNotIn("'unsafe-inline'", policy)
        self.assertNotIn("'unsafe-eval'", policy)

    def test_login_has_effective_policy_and_does_not_generate_nonce(self):
        response = self.client.get(reverse("account_login"))
        self.assertEqual(response.status_code, 200)
        self.assert_policy(response[CSP_HEADER])
        self.assertNotIn(REPORT_HEADER, response)
        self.assertNotIn("'nonce-", response[CSP_HEADER])
        self.assertFalse(response.wsgi_request.csp_nonce)
        self.assert_private(response)

    def test_home_uses_a_distinct_nonce_per_response_and_keeps_sri(self):
        self.client.force_login(self.admin)
        nonces = []
        for _ in range(2):
            response = self.client.get(reverse("Home"))
            self.assertEqual(response.status_code, 200)
            self.assert_private(response)
            nonce = re.search(r"'nonce-([^']+)'", response[CSP_HEADER])[1]
            self.assertContains(
                response,
                f'nonce="{nonce}" src="https://cdn.jsdelivr.net/npm/echarts@6.1.0/',
            )
            self.assertContains(response, 'integrity="sha384-')
            nonces.append(nonce)
        self.assertNotEqual(*nonces)

    @override_settings(
        CONTENT_SECURITY_POLICY=None,
        CONTENT_SECURITY_POLICY_REPORT_ONLY=settings.CONTENT_SECURITY_POLICY,
    )
    def test_report_only_uses_the_same_policy_and_nonce_without_effective_header(self):
        response = self.client.get("/prueba-csp/nonce/")
        self.assertNotIn(CSP_HEADER, response)
        self.assert_policy(response[REPORT_HEADER])
        nonce = response.content.decode("ascii")
        self.assertIn(f"'nonce-{nonce}'", response[REPORT_HEADER])
        self.assert_private(response)

    def test_login_redirects_and_app_errors_are_protected(self):
        for url in (reverse("Home"), reverse("panol:carrito"), reverse("admin:index")):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn("next=", response["Location"])
                self.assert_private(response)
                self.assertIn(CSP_HEADER, response)

        self.client.force_login(self.restricted)
        response = self.client.get(reverse("panol:academico"), {"opciones": "1"})
        self.assertEqual(response.status_code, 403)
        self.assert_private(response)
        self.assertIn(CSP_HEADER, response)
        response = self.client.get("/prueba-csp/no-existe/")
        self.assertEqual(response.status_code, 404)
        self.assert_private(response)
        self.assertIn(CSP_HEADER, response)

        with self.assertLogs("django.request", level="ERROR"):
            response = Client(raise_request_exception=False).get("/prueba-csp/error/")
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "No pudimos completar la acción", status_code=500)
        self.assert_private(response)
        self.assertIn(CSP_HEADER, response)
        self.assertNotIn("'nonce-", response[CSP_HEADER])

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_https_redirect_protects_sensitive_path_even_without_trailing_slash(self):
        response = self.client.get("/perfil")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "https://testserver/perfil")
        self.assert_private(response)

    def test_sensitive_non_html_is_private_before_authentication(self):
        for url in (
            "/panol/prueba-csp/pdf/",
            "/panol/prueba-csp/csv/",
            "/panol/prueba-csp/redirect/",
            "/media/prueba-csp/avatar.webp",
            "/prueba-csp/nonce/",
        ):
            with self.subTest(url=url):
                self.assert_private(self.client.get(url))

        response = self.client.get("/prueba-csp/xhtml/")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response["Vary"], "*")

    def test_non_html_outside_sensitive_routes_is_private_with_session(self):
        url = "/prueba-csp/json/"
        public = self.client.get(url)
        self.assertEqual(public["Cache-Control"], PUBLIC_CACHE)
        self.assertFalse(public.wsgi_request.csp_nonce)

        self.client.force_login(self.without_profile)
        private = self.client.get(url)
        self.assert_private(private)
        self.assertIn("Accept-Encoding", private["Vary"].split(", "))

    def test_academic_options_remain_private_and_require_admin(self):
        url = reverse("panol:academico")
        response = self.client.get(url, {"opciones": "1"})
        self.assertEqual(response.status_code, 302)
        self.assert_private(response)
        self.client.force_login(self.admin)
        response = self.client.get(url, {"opciones": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("asignatura", response.json())
        self.assert_private(response)

    def test_static_assets_keep_cache_with_session_but_html_is_private(self):
        self.client.force_login(self.admin)
        for status in (200, 206, 304):
            with self.subTest(status=status):
                response = self.client.get(f"/static/prueba-csp/{status}/interfaz.js")
                self.assertEqual(response.status_code, status)
                self.assertEqual(response["Cache-Control"], PUBLIC_CACHE)
                self.assertFalse(response.wsgi_request.csp_nonce)
        response = self.client.get("/static/prueba-csp/html/")
        self.assert_private(response)
        self.assertIn("Accept-Encoding", response["Vary"].split(", "))
