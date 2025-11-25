# news/templatetags/news_extras.py
from django import template
from django.db.models.functions import Coalesce
from news.models import Post

register = template.Library()

@register.inclusion_tag("news/_latest_news_cards.html", takes_context=True)
def latest_news_cards(context, limit=3):
    """
    Rend uniquement les colonnes <div class="col-..."> des 3 (max) dernières actus publiées,
    triées par published_at (fallback updated_at).
    À insérer dans un <div class="row ..."> du template appelant.
    """
    qs = (
        Post.objects.filter(is_published=True)
        .annotate(sort_date=Coalesce("published_at", "updated_at"))
        .order_by("-sort_date")[:limit]
    )
    return {"posts": qs, "request": context.get("request")}
