# home/views.py
from django.shortcuts import render
from locations.models import Location
from news.models import Post

def home(request):
    locations = Location.objects.filter(
        is_active=True,
        latitude__isnull=False,
        longitude__isnull=False
    )

    latest_news = (
        Post.objects
        .filter(is_published=True)
        .order_by("-published_at")[:3]
    )

    return render(request, "home/index.html", {
        "locations": locations,
        "latest_news": latest_news,
    })

def home_page_view(request):
    return render(request, "home/home.html")

