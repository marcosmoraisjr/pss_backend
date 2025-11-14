# app_core/utils.py
from django.urls import reverse

def user_avatar(user):
    """
    Retorna a URL do avatar para o Jazzmin.
    - Usa sua rota /core/avatar/<id>/ (que você já disse que funciona).
    - Se algo falhar, usa um avatar padrão do AdminLTE.
    """
    try:
        if user and user.id:
            # Se a sua rota se chama diferente de "core_avatar", troque para a URL direta:
            # return f"/core/avatar/{user.id}/"
            return reverse("core_avatar", args=[user.id])
    except Exception:
        pass
    return "/static/vendor/adminlte/img/user2-160x160.jpg"