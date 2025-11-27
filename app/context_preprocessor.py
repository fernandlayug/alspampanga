from app.models import School_Year

def school_years(request):
    return {
        "school_year": School_Year.objects.all().order_by("-sy_start")
    }
