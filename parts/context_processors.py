from .models import Category

from .models import Vehicle


def global_categories(request):

    categories = Category.objects.all().order_by('name')

    return {
        'categories': categories
    }

def vehicle_makes(request):

    makes = (
        Vehicle.objects
        .values_list(
            'make',
            flat=True
        )
        .distinct()
        .order_by('make')
    )

    return {
        'vehicle_makes': makes
    }