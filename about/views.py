from django.shortcuts import render

def about_view(request):
    # Page statique, pas de contexte obligatoire ici
    return render(request, "about/about.html")




