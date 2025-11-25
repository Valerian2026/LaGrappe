from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Profile

User = get_user_model()

class SignUpForm(UserCreationForm):
    first_name = forms.CharField(label="Prénom", required=False)
    last_name  = forms.CharField(label="Nom", required=False)
    email      = forms.EmailField(label="Email", required=False)
    role = forms.ChoiceField(
        label="Rôle",
        choices=Profile.Roles.choices,
        initial=Profile.Roles.EMPLOYE
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2", "role")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name  = self.cleaned_data.get("last_name", "")
        user.email      = self.cleaned_data.get("email", "")
        if commit:
            user.save()
            # rattache/maj le profil avec le rôle choisi
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = self.cleaned_data["role"]
            profile.save()
        return user
