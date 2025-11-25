from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify

class MonModele(models.Model):
    # autres champs...
    image = models.ImageField(upload_to='images/')


class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blog_posts")
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Slug auto à partir du titre (unique)
        if not self.slug:
            base = slugify(self.title)[:50]
            slug = base
            n = 1
            while BlogPost.objects.filter(slug=slug).exists():
                n += 1
                slug = f"{base}-{n}"
            self.slug = slug
        super().save(*args, **kwargs)
