from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Part

def search_parts(request):
    parts = Part.objects.all().prefetch_related(
        'fitment_set__vehicle',
        'oenumber_set'
    )

    q = request.GET.get('q')
    make = request.GET.get('make')
    model = request.GET.get('model')
    year = request.GET.get('year')
    engine = request.GET.get('engine')
    category = request.GET.get('category')

    # ================= SMART SEARCH =================
    if q:
        parts = parts.filter(
            Q(part_number__icontains=q) |
            Q(name__icontains=q) |
            Q(fitment__vehicle__make__icontains=q) |
            Q(fitment__vehicle__model__icontains=q) |
            Q(oenumber__oe_number__icontains=q)
        )

    # ================= FIXED VEHICLE FILTER =================
    if make or model or year or engine:
        parts = parts.filter(fitment__isnull=False)

        if make:
            parts = parts.filter(fitment__vehicle__make=make)

        if model:
            parts = parts.filter(fitment__vehicle__model=model)

        if year:
            parts = parts.filter(fitment__vehicle__year_range=year)

        if engine:
            parts = parts.filter(fitment__vehicle__engine=engine)

    # ================= CATEGORY =================
    if category:
        parts = parts.filter(category__name__icontains=category)

    parts = parts.distinct()

    # ================= PAGINATION =================
    paginator = Paginator(parts, 12)
    page = request.GET.get('page', 1)
    page_obj = paginator.get_page(page)

    return JsonResponse({
        "results": [
            {
                "part_number": p.part_number,
                "name": p.name,
                "price": str(p.price),
                "image": p.image.url if p.image else "/static/no-image.png"
            } for p in page_obj
        ],
        "page": page_obj.number,
        "total_pages": paginator.num_pages
    })