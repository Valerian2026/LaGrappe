from django.shortcuts import render
from django.shortcuts import  get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView
from django.urls import reverse_lazy
from news.models import Post

def home(request):
    latest_news = (
        Post.objects.filter(is_published=True)
        .order_by("-created_at")[:3]
    )
    return render(request, "home/index.html", {"latest_news": latest_news})

def home_page_view(request):
    return render(request, "home/home.html")

