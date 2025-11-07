# app_core/tests.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from app_core.models import Profile

# Executar #No terminal do seu ambiente Django: # #python manage.py test app_core # 
# Dica: o teste usa apenas memória (sem precisar de arquivos reais), então é rápido e seguro. 
# app_core/tests.py
# Se você tiver um helper callable de URL, ajuste o import abaixo:
# Ex.: from app_core.utils import user_avatar_url
def user_avatar_url(user_id: int | None) -> str:
    # Ajuste se sua função real gerar URLs diferentes
    return f"/core/avatar/{'me' if user_id is None else user_id}/"

PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00IHDR"  # qualquer cabeçalho PNG válido

class AvatarViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="user_teste",
            password="senha123",
            first_name="User",
            last_name="Teste",
            email="user@exemplo.com",
        )

        # Reaproveita o Profile criado por signal (se existir) ou cria um novo sem duplicar
        self.profile, _ = Profile.objects.get_or_create(
            user=self.user,
            defaults={
                "avatar_bytes": PNG_BYTES,
                "avatar_content_type": "image/png",
            },
        )

        # Garante avatar presente por padrão
        if not self.profile.avatar_bytes:
            self.profile.avatar_bytes = PNG_BYTES
            self.profile.avatar_content_type = "image/png"
            self.profile.save(update_fields=["avatar_bytes", "avatar_content_type"])

    def test_avatar_by_id_requires_login(self):
        """A view /core/avatar/<id>/ exige login"""
        resp = self.client.get(f"/core/avatar/{self.user.id}/")
        self.assertIn(resp.status_code, (302, 301))
        # Deve redirecionar para login com next
        self.assertIn("login", resp.headers.get("Location", ""))

    def test_avatar_me_authenticated(self):
        """Usuário autenticado acessa /core/avatar/me/"""
        self.client.login(username="user_teste", password="senha123")
        resp = self.client.get("/core/avatar/me/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("Content-Type"), "image/png")
        self.assertGreater(len(resp.content), 0)

    def test_avatar_by_id_authenticated(self):
        """Usuário autenticado acessa /core/avatar/<id>/"""
        self.client.login(username="user_teste", password="senha123")
        resp = self.client.get(f"/core/avatar/{self.user.id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("Content-Type"), "image/png")
        self.assertGreater(len(resp.content), 0)

    def test_avatar_me_fallback(self):
        """Usuário sem avatar deve ser redirecionado para default_avatar.png"""
        # Zera o avatar para simular ausência
        self.profile.avatar_bytes = None
        self.profile.avatar_content_type = None
        self.profile.save(update_fields=["avatar_bytes", "avatar_content_type"])

        self.client.login(username="user_teste", password="senha123")
        resp = self.client.get("/core/avatar/me/")
        # Pode ser 302 (redirect) para um static, ou 404 se você optar por isso.
        # Aqui assumimos redirect para /static/img/default_avatar.png
        self.assertIn(resp.status_code, (302, 301))
        self.assertTrue(
            resp.headers.get("Location", "").endswith("/static/img/default_avatar.png"),
            msg=f"Esperava redirect para default_avatar.png, mas veio {resp.headers.get('Location')}",
        )

    def test_user_avatar_url_callable(self):
        """Callable user_avatar_url retorna URLs corretas"""
        # Se você tiver o helper real, use-o aqui
        me_url = user_avatar_url(None)
        by_id_url = user_avatar_url(self.user.id)
        self.assertEqual(me_url, "/core/avatar/me/")
        self.assertEqual(by_id_url, f"/core/avatar/{self.user.id}/")
