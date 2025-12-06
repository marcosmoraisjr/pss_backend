from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse


@staff_member_required
def admin_dashboard_metrics(request):
    return JsonResponse()