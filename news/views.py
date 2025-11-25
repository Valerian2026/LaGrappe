from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Post, Comment
from .forms import CommentForm
# news/views.py (extrait de admin_post_create)
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models.functions import Coalesce
from django.shortcuts import render, redirect
from .forms import PostForm

def is_staff(user):
    return user.is_authenticated and user.is_staff

@login_required
@user_passes_test(is_staff)
def admin_post_list(request):
    qs = (
        Post.objects.all()
        .annotate(sort_date=Coalesce("published_at", "updated_at"))
        .order_by("-sort_date")
    )
    paginator = Paginator(qs, 10)
    page = request.GET.get("page")
    posts = paginator.get_page(page)
    return render(request, "news/admin_post_list.html", {"posts": posts})


@login_required
@user_passes_test(is_staff)
@require_POST
def admin_post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    title = post.title
    post.delete()
    messages.success(request, f"Publication « {title} » supprimée.")
    # on revient soit à la liste admin, soit là d'où on vient
    return redirect(request.POST.get("next") or "news:admin_list")

@login_required
@user_passes_test(is_staff)
def admin_post_create(request):
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)

            # >>> Correctif clé : si 'author' est un FK -> on assigne l'objet User
            if hasattr(post, "author_id"):
                post.author = request.user

            post.save()
            messages.success(request, "Actualité créée avec succès.")
            try:
                return redirect(post.get_absolute_url())
            except Exception:
                return redirect("c:list")
        else:
            messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = PostForm()
    return render(request, "news/admin_post_form.html", {"form": form})


@login_required
@user_passes_test(is_staff)
def admin_post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            updated = form.save(commit=False)
            # on ne touche pas à updated.author (FK User)
            updated.save()
            messages.success(request, "Actualité mise à jour avec succès.")
            # vers détail si disponible, sinon liste
            try:
                return redirect(updated.get_absolute_url())
            except Exception:
                return redirect("news:admin_list")
        else:
            messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = PostForm(instance=post)

    return render(request, "news/admin_post_edit.html", {"form": form, "post": post})

def post_list(request):
    qs = Post.objects.filter(is_published=True)
    paginator = Paginator(qs, 8)
    page = request.GET.get("page")
    posts = paginator.get_page(page)
    return render(request, "news/post_list.html", {"posts": posts})

def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, is_published=True)
    form = CommentForm()
    # Arbre de commentaires (racine = parent=None)
    root_comments = post.comments.filter(parent__isnull=True, is_active=True).select_related("user")
    return render(request, "news/post_detail.html", {
        "post": post,
        "form": form,
        "root_comments": root_comments,
    })

@require_POST
def add_comment(request, slug):
    post = get_object_or_404(Post, slug=slug, is_published=True)
    form = CommentForm(request.POST)
    parent_id = request.POST.get("parent_id")
    parent = None
    if parent_id:
        parent = get_object_or_404(Comment, id=parent_id, post=post, is_active=True)

    if form.is_valid():
        content = form.cleaned_data["content"].strip()
        if not content:
            messages.warning(request, "Le commentaire est vide.")
            return redirect(post.get_absolute_url())

        comment = Comment(
            post=post,
            content=content,
            parent=parent,
        )
        if request.user.is_authenticated:
            comment.user = request.user
        else:
            comment.name = form.cleaned_data.get("name", "")
            comment.email = form.cleaned_data.get("email", "")
        comment.save()
        messages.success(request, "Commentaire publié.")
    else:
        messages.error(request, "Formulaire invalide.")

    return redirect(post.get_absolute_url())
