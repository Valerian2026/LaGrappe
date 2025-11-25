from django.shortcuts import render

def contact_page(request):
    return render(request, "contact/contact.html")   # ton fichier contact.html dans templates/contact/