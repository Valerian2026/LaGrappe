from django import forms
from .models import BlogPost

class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = ["title", "content", "is_public"]
        labels = {
            "title": "Titre",
            "content": "Contenu",
            "is_public": "Rendre public",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Petites classes Bootstrap
        self.fields["title"].widget.attrs.update({"class": "form-control"})
        self.fields["content"].widget.attrs.update({"class": "form-control", "rows": 8})
        self.fields["is_public"].widget.attrs.update({"class": "form-check-input"})
