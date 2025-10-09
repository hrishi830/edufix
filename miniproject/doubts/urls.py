from django.urls import path
from . import views

urlpatterns = [
    # Main feed page
    path('', views.doubt_list, name='doubt_list'),
    
    # Detail page for a single doubt
    path('<int:pk>/', views.doubt_detail, name='doubt_detail'),
    
    # Page to create a new doubt
    path('create/', views.create_doubt, name='create_doubt'),
    
    # URL to add an answer to a specific doubt
    path('<int:pk>/add_answer/', views.add_answer, name='add_answer'),
    
    # AJAX vote endpoint for answers
    path('answer/<int:answer_id>/<str:vote_type>/ajax/', views.ajax_vote_answer, name='ajax_vote_answer'),
    
    # User signup page
    path('signup/', views.signup_view, name='signup'),
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
]