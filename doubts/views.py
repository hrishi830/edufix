from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from .models import Doubt, Answer, AnswerVote, Category
from django.db.models import Q, F, Count
from .models import Doubt, Category
from django.utils.text import slugify

@login_required
def user_dashboard(request):
    # Fetch all doubts and answers for the currently logged-in user
    user_doubts = Doubt.objects.filter(created_by=request.user).order_by('-created_at')
    user_answers = Answer.objects.filter(created_by=request.user).order_by('-created_at')

    context = {
        'user_doubts': user_doubts,
        'user_answers': user_answers,
    }
    return render(request, 'doubts/dashboard.html', context)
# ---------------------------
# Doubts List (homepage feed)
# ---------------------------
def doubt_list(request):
    category_slug = request.GET.get('category')
    search_query = request.GET.get('q')

    # Start with all doubts, then apply filters
    doubts = Doubt.objects.all()

    # Filter by category if a slug is provided
    if category_slug:
        doubts = doubts.filter(category__slug=category_slug)
    
    # Filter by search query if one is provided
    if search_query:
        doubts = doubts.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        ).distinct()

    # Prefetch related answers for performance
    doubts = doubts.prefetch_related('answers')

    # Order the doubts by creation date
    doubts = doubts.order_by('-created_at')

    # Get all categories for the sidebar
    categories = Category.objects.all()

    # Pass all necessary data to the template
    return render(request, "doubts/doubt_list.html", {
        "doubts": doubts,
        "categories": categories,
        "selected_category": category_slug,
        "search_query": search_query,
    })

# ---------------------------
# Single Doubt Detail
# ---------------------------
def doubt_detail(request, pk):
    doubt = get_object_or_404(Doubt, pk=pk)
    
    if request.method == "POST" and request.user.is_authenticated:
        text = request.POST.get("text")
        if text:
            Answer.objects.create(
                doubt=doubt,
                text=text,
                created_by=request.user,
            )
        return redirect("doubt_detail", pk=pk)

    answers = doubt.answers.all().order_by(F('upvotes').desc(nulls_last=True), '-created_at')

    return render(request, "doubts/doubt_detail.html", {
        "doubt": doubt,
        "answers": answers,
    })


# ---------------------------
# User Signup
# ---------------------------
 
# doubts/views.py
def signup_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("doubt_list")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})

# ---------------------------
# Create Doubt (separate page)
# ---------------------------
@login_required
def create_doubt(request):
    # Fetch all categories to populate the dropdown
    categories = Category.objects.all()

    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        category_id = request.POST.get("category_id")
        new_category_name = request.POST.get("new_category")

        # Handle user-created categories
        if new_category_name:
            # Create a slug from the new category name
            category_slug = slugify(new_category_name)
            # Find or create the category
            category, created = Category.objects.get_or_create(
                slug=category_slug,
                defaults={'name': new_category_name}
            )
            category_id = category.id
        
        if title and description and category_id:
            Doubt.objects.create(
                title=title,
                description=description,
                created_by=request.user,
                category_id=category_id
            )
            return redirect("doubt_list")

    return render(request, "doubts/create_doubt.html", {"categories": categories})


# ---------------------------
# Add Answer (separate page)
# ---------------------------
@login_required
def add_answer(request, pk):
    doubt = get_object_or_404(Doubt, id=pk)

    if request.method == "POST":
        text = request.POST.get("text")
        if text:
            Answer.objects.create(
                doubt=doubt,
                text=text,
                created_by=request.user
            )
        return redirect("doubt_detail", pk=doubt.id)

    return render(request, "doubts/add_answer.html", {"doubt": doubt})


# ---------------------------
# AJAX Voting (upvote/downvote)
# ---------------------------
@login_required
@require_POST
def ajax_vote_answer(request, answer_id, vote_type):
    answer = get_object_or_404(Answer, id=answer_id)

    vote, created = AnswerVote.objects.get_or_create(
        answer=answer, user=request.user,
        defaults={"vote_type": vote_type}
    )

    if not created:
        if vote.vote_type == vote_type:
            vote.delete()
        else:
            vote.vote_type = vote_type
            vote.save()

    upvotes = AnswerVote.objects.filter(answer=answer, vote_type="UP").count()
    downvotes = AnswerVote.objects.filter(answer=answer, vote_type="DOWN").count()
    
    answer.upvotes = upvotes - downvotes
    answer.save()

    return JsonResponse({
        "success": True,
        "answer_id": answer.id,
        "upvotes": upvotes,
        "downvotes": downvotes,
        "score": answer.upvotes
    })

# ---------------------------
# API: JSON Public feed
# ---------------------------
def public_feed(request):
    doubts = Doubt.objects.all().order_by("-created_at")
    data = []
    for d in doubts:
        data.append({
            "id": d.id,
            "title": d.title,
            "description": d.description,
            "created_at": d.created_at,
            "created_by": d.created_by.username if d.created_by else None,
            "answers": [
                {
                    "id": a.id,
                    "text": a.text,
                    "created_at": a.created_at,
                    "created_by": a.created_by.username if a.created_by else None,
                    "upvotes": AnswerVote.objects.filter(answer=a, vote_type="UP").count(),
                    "downvotes": AnswerVote.objects.filter(answer=a, vote_type="DOWN").count(),
                }
                for a in d.answers.all().order_by('-upvotes', '-created_at')
            ]
        })
    return JsonResponse(data, safe=False)