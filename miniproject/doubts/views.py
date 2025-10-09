from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.db.models import Q, F, Count
from django.utils.text import slugify # Used for creating URL-friendly category names

from .models import Doubt, Answer, AnswerVote, Category # Ensure all models are imported

# -------------------------------------------------------------
# CORE APP VIEWS (HTML Rendering)
# -------------------------------------------------------------

def doubt_list(request):
    category_slug = request.GET.get('category')
    search_query = request.GET.get('q')

    # Start with all doubts
    doubts = Doubt.objects.all().order_by('-created_at')

    # Apply category filter
    if category_slug:
        doubts = doubts.filter(category__slug=category_slug)
    
    # Apply search filter (using Q objects for OR logic)
    if search_query:
        doubts = doubts.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        ).distinct()

    # Pre-fetch for performance and pass context
    categories = Category.objects.all()

    return render(request, "doubts/doubt_list.html", {
        "doubts": doubts,
        "categories": categories,
        "selected_category": category_slug,
        "search_query": search_query,
    })

def doubt_detail(request, pk):
    """Handles single doubt display and embedded answer submission."""
    doubt = get_object_or_404(Doubt, pk=pk)
    
    # Handle direct answer submission via POST request on the detail page
    if request.method == "POST" and request.user.is_authenticated:
        text = request.POST.get("text")
        image_file = request.FILES.get('answer_image') # Retrieve image file

        if text or image_file: # Only create if there is text OR an image
            Answer.objects.create(
                doubt=doubt,
                text=text,
                created_by=request.user,
                image=image_file # Save the image
            )
        return redirect("doubt_detail", pk=pk)

    # Order answers by vote score (upvotes field holds net score)
    answers = doubt.answers.all().order_by(F('upvotes').desc(nulls_last=True), '-created_at')

    return render(request, "doubts/doubt_detail.html", {
        "doubt": doubt,
        "answers": answers,
    })


@login_required
def create_doubt(request):
    """Handles the form submission for creating a new doubt (with image/category logic)."""
    categories = Category.objects.all()

    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        category_id = request.POST.get("category_id")
        new_category_name = request.POST.get("new_category")
        image_file = request.FILES.get('doubt_image')

        # --- Custom Category Logic ---
        if new_category_name:
            category_slug = slugify(new_category_name)
            category, created = Category.objects.get_or_create(
                slug=category_slug,
                defaults={'name': new_category_name}
            )
            category_id = category.id
        # --- End Custom Category Logic ---
        
        if title and description and category_id:
            Doubt.objects.create(
                title=title,
                description=description,
                created_by=request.user,
                category_id=category_id,
                image=image_file
            )
            return redirect("doubt_list")

    return render(request, "doubts/create_doubt.html", {"categories": categories})


@login_required
def user_dashboard(request):
    """Displays user's personal contributions (Doubts asked and Answers given)."""
    # 1. Fetch user's content
    user_doubts = Doubt.objects.filter(created_by=request.user).order_by('-created_at')
    user_answers = Answer.objects.filter(created_by=request.user).order_by('-created_at')

    # 2. Calculate unique categories explored for the stats card
    categories_explored_count = user_doubts.values_list('category', flat=True).distinct().count()

    context = {
        'user_doubts': user_doubts,
        'user_answers': user_answers,
        'categories_explored_count': categories_explored_count,
    }
    return render(request, 'doubts/dashboard.html', context)


# -------------------------------------------------------------
# AUTHENTICATION VIEWS
# -------------------------------------------------------------

def signup_view(request):
    """Handles user registration using Django's built-in UserCreationForm."""
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("doubt_list")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


# -------------------------------------------------------------
# AJAX VIEWS
# -------------------------------------------------------------

@login_required
@require_POST
def ajax_vote_answer(request, answer_id, vote_type):
    """Processes AJAX upvote/downvote requests and updates scores."""
    answer = get_object_or_404(Answer, id=answer_id)

    # Toggle vote logic (Your existing, correct implementation)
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

    # Recalculate votes
    upvotes = AnswerVote.objects.filter(answer=answer, vote_type="UP").count()
    downvotes = AnswerVote.objects.filter(answer=answer, vote_type="DOWN").count()
    
    # Update stored net score
    answer.upvotes = upvotes - downvotes
    answer.save()

    return JsonResponse({
        "success": True,
        "answer_id": answer.id,
        "upvotes": upvotes,
        "downvotes": downvotes,
        "score": answer.upvotes
    })


# -------------------------------------------------------------
# DEPRECATED/UTILITY VIEWS
# -------------------------------------------------------------

# Note: The add_answer and public_feed views below are often redundant
# if logic is merged into doubt_detail and doubt_list, but are kept 
# here for completeness based on previous discussions.

@login_required
def add_answer(request, pk):
    """Handles answer submission via a separate page (Now mostly handled by doubt_detail)."""
    doubt = get_object_or_404(Doubt, id=pk)

    if request.method == "POST":
        text = request.POST.get("text")
        image_file = request.FILES.get('answer_image') # Retrieve image file

        if text or image_file:
            Answer.objects.create(
                doubt=doubt,
                text=text,
                created_by=request.user,
                image=image_file # Save the image
            )
        return redirect("doubt_detail", pk=doubt.id)

    return render(request, "doubts/add_answer.html", {"doubt": doubt})


def public_feed(request):
    """Utility API endpoint (JSON) - Used for demonstration or external clients."""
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