# app_company/views.py
import base64
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.http import require_http_methods
from .models import Company
from .forms import CompanyForm

@require_http_methods(['GET', 'POST'])
def company_create(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES)
        if form.is_valid():
            company = form.save(commit=False)
            f = request.FILES.get('logo_file')
            if f:
                data = f.read()
                company.logo_data = data
                company.logo_filename = getattr(f, 'name', None)
                company.logo_content_type = getattr(f, 'content_type', None)
                company.logo_size = len(data)
            company.save()
            return redirect('app_company:company_detail', pk=company.pk)
    else:
        form = CompanyForm()
    return render(request, 'app_company/company_form.html', {'form': form})

def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk)
    # para exibir no template, criamos data URI se houver logo
    logo_data_uri = None
    if company.logo_data and company.logo_content_type:
        b64 = base64.b64encode(company.get_logo_bytes()).decode('ascii')
        logo_data_uri = f"data:{company.logo_content_type};base64,{b64}"
    return render(request, 'app_company/company_detail.html', {'company': company, 'logo_data_uri': logo_data_uri})

def company_logo(request, pk):
    """
    Endpoint que retorna os bytes do logo (útil para <img src="/companies/<pk>/logo/">).
    """
    company = get_object_or_404(Company, pk=pk)
    if not company.logo_data:
        return HttpResponse(status=404)
    content_type = company.logo_content_type or 'application/octet-stream'
    return HttpResponse(company.get_logo_bytes(), content_type=content_type)
