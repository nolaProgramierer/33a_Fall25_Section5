from django.shortcuts import render
from django.http import (
    HttpResponseRedirect, 
    JsonResponse
)
from django.db import IntegrityError
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.urls import reverse
from django.shortcuts import get_object_or_404
from django import forms
import json
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.views.decorators.http import require_POST, require_http_methods

from django.forms import ModelForm
from .models import User, Piano, Vote


# ----------------------------------------------------------------
# Forms
# ----------------------------------------------------------------

# ModelForm class to create a piano
class CreatePianoForm(ModelForm):
    class Meta:
        model = Piano
        fields = ['brand', 'price', 'size', 'imageUrl']
   
   # Add class to all visible model form fields
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for visible in self.visible_fields():
            visible.field.widget.attrs["class"] = "form-control mb-3"


# Form from 'Form' class
class CreatePianoFormsForm(forms.Form):

    brand = forms.CharField(max_length=48)
    price = forms.DecimalField(max_digits=16, decimal_places=0)
    size = forms.IntegerField(min_value=50)
    imageUrl = forms.URLField(label="Image URL:")

    brand.widget.attrs.update({"class": "form-control mb-3"})
    price.widget.attrs.update({"class": "form-control mb-3"})
    size.widget.attrs.update({"class": "form-control mb-3"})
    imageUrl.widget.attrs.update({"class": "form-control mb-3"})

  
# ----------------------------------------------------------------
# Views
# ----------------------------------------------------------------

# Listing all pianos
def index(request):
    # Annotate each Piano object with the count of upvotes (vote_type=1) 
    # and order the results alphabetically by brand.
    pianos = ( 
        Piano.objects.annotate(
        upvote_count=Count("piano_votes", filter=Q(piano_votes__vote_type=1))
        )
        .order_by("brand")
    )
    return render(request, "piano_app/index.html", {"pianos": pianos})


# Add a piano w/ ModelForm
@login_required
def add_piano(request):
    if request.method == "POST":
        user = User.objects.get(pk=request.user.id)
       
       # Populate the form with the request object
        form = CreatePianoForm(request.POST)
        
        # Server side validation
        if form.is_valid():
            # Bind data to form, don't save to db
            piano = form.save(commit=False)
            # Add the user object as the foreign key reference
            piano.owner = user
            # Save piano instance
            piano.save()

            messages.success(request, "Your piano has been added.")

            return HttpResponseRedirect(reverse("index"))

        return render(request, "piano_app/add_piano.html", {"form": form})

    return render(request, "piano_app/add_piano.html", 
                  {"form": CreatePianoForm()})


# Add a piano Django forms
@login_required
def add_piano2(request):
    if request.method == "POST":
        # Binding data to the form
        form = CreatePianoFormsForm(request.POST)
        # Return user object of logged-in user
        user = User.objects.get(pk=request.user.id)
        # Extract data from bound form for new model object
        if form.is_valid():
            brand = form.cleaned_data["brand"]
            price = form.cleaned_data["price"]
            size = form.cleaned_data["size"]
            image = form.cleaned_data["imageUrl"]
            piano = Piano(
                brand=brand, 
                price=price, 
                size=size, 
                imageUrl=image,
                owner=user
                )
            piano.save()

        return HttpResponseRedirect(reverse("index"))
    
    return render(request, "piano_app/add_piano2.html", 
                  {"form": CreatePianoFormsForm()})
    

# Add a piano functionality w/ HTML
@login_required
def add_piano1(request):
    if request.method == "POST":
        user = User.objects.get(pk=request.user.id)
        brand = request.POST["brand"]
        price = request.POST["price"]
        size = request.POST["size"]
        url = request.POST["imageUrl"]

        new_piano = Piano(
                brand=brand, 
                price=price, 
                size=size, 
                imageUrl=url, 
                owner=user
                )
        try:
            new_piano.save()
        except IntegrityError:
            return render(request, "piano_app/add_piano1.html", 
                          {"msg": "Did not save piano"})
        
        return HttpResponseRedirect(reverse("index"))
    
    return render(request, "piano_app/add_piano1.html")


#View piano details
def piano_detail(request, piano_id):
    piano = get_object_or_404(Piano, pk=piano_id)  
    last_user_vote = (Vote.objects.
                        filter(item=piano, voter=request.user)
                        .first()
                        )
    return render(request, "piano_app/piano_detail.html", 
                      {"piano": piano, 
                       "last_user_vote": last_user_vote})


# Asynchronous voting for a piano
@login_required
@require_http_methods(["PUT"])
def vote(request, piano_id):
    try:
        # Convert JSON to python dictionary
        data = json.loads(request.body)
        vote_type = data.get("vote_type")

        if vote_type not in (-1, 1):
            return JsonResponse({"error": "Incorrect vote type"}, status=400)

    # Handle malformed syntax
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)
    
    piano = get_object_or_404(Piano, pk=piano_id)
    
    if request.user == piano.owner:
        return JsonResponse({"error": "Owner can't vote on own item"}, 
                            status=403)
    
    # Retrieve or create the vote object
    vote, created = Vote.objects.get_or_create(
        voter=request.user,
        item=piano,
        defaults={"vote_type": vote_type}
    )

    # Handle existing vote value
    if not created:
        if vote.vote_type == vote_type:
            
            # No change needed, just return current count
            return JsonResponse({
                "vote_count": piano.upvotes,
                "vote_type": vote_type
                })
        
        # Update vote (upvote or downvote)
        vote.vote_type = vote_type
        vote.save(update_fields=["vote_type"])

    return JsonResponse({
        "vote_count": piano.upvotes,
        "vote_type": vote_type
    })
        
        
        
@login_required
@require_POST
def delete_piano(request, piano_id):
    piano = get_object_or_404(Piano, id=piano_id)
    if piano.owner.id != request.user.id:
        return JsonResponse({"error": "You must be an owner to delete a piano"})
    
    piano.delete()

    return JsonResponse({"brand": piano.brand,
                         "message": "Piano deletion successful",
                         })


def login_view(request):
    if request.method == "POST":
        # Attempt to sign user in
        username = request.POST["username"]
        # email = request.POST["email"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "piano_app/login.html", {
                "message": "Invalid username and/or password."})
    else:
        return render(request, "piano_app/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]
       
        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "piano_app/register.html", {
                "message": "Passwords must match."
            })
        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "piano_app/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    return render(request, "piano_app/register.html")


