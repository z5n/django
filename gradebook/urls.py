from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name = 'home'),
    path('accounts/login/', auth_views.LoginView.as_view(template_name = 'registration/login.html'), name = 'login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name = 'logout'),
    path('accounts/signup/', views.signup, name = 'signup'),
    path('dashboard/', views.dashboard, name = 'dashboard'),
    path('courses/new/', views.course_create, name = 'course_create'),
    path('courses/<int:course_id>/', views.course_detail, name = 'course_detail'),
    path('courses/<int:course_id>/enroll/', views.enroll_student, name = 'enroll_student'),
    path('courses/<int:course_id>/assignments/new/', views.assignment_create, name = 'assignment_create'),
    path('courses/<int:course_id>/grades/', views.student_course, name = 'student_course'),
    path('assignments/<int:assignment_id>/', views.assignment_roster, name = 'assignment_roster'),
    path('assignments/<int:assignment_id>/students/<int:student_id>/grade/', views.grade_student, name = 'grade_student'),
]
