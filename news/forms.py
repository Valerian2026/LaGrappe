from django import forms
from .models import Comment
from django.utils.text import slugify
from .models import Post
# news/forms.py

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["title", "summary", "body", "cover", "is_published"]  # PAS 'author' !
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Titre de l’actualité"}),
            "summary": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Résumé (optionnel)"}),
            "body": forms.Textarea(attrs={"class": "form-control", "rows": 8, "placeholder": "Contenu"}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def save(self, commit=True):
        obj = super().save(commit=False)
        # Auto-slug si ton modèle a slug blank=True
        if hasattr(obj, "slug") and not obj.slug:
            obj.slug = slugify(self.cleaned_data.get("title", ""))[:220]
        if commit:
            obj.save()
        return obj

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["content", "name", "email"]
        widgets = {
            "content": forms.Textarea(attrs={"rows": 3, "placeholder": "Écrire un commentaire…", "class": "form-control"}),
            "name": forms.TextInput(attrs={"placeholder": "Votre nom (si invité)", "class": "form-control"}),
            "email": forms.EmailInput(attrs={"placeholder": "Votre email (si invité)", "class": "form-control"}),
        }
        labels = {
            "content": "",
            "name": "",
            "email": "",
        }
