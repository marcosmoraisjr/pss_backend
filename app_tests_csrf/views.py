# app_tests_csrf/views.py
from django.http import JsonResponse
from django.views.decorators.http import require_POST

@require_POST
def test_csrf_endpoint(request):
    try:
        body_text = request.body.decode('utf-8') if request.body else ""
    except Exception:
        body_text = "<não decodificável>"
    return JsonResponse({
        "csrf_passou": True,
        "user": request.user.username if request.user.is_authenticated else "anon",
        "post_data": body_text
    })
