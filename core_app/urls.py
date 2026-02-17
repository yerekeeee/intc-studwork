from django.urls import path
from . import views

urlpatterns = [
    # --- Авторизация ---
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # --- Главная страница (Дашборд) ---
    path('', views.dashboard, name='dashboard'),

    # --- Действия Студента ---
    path('submit/<int:assignment_id>/', views.submit_assignment, name='submit_assignment'),

    # --- Действия Преподавателя ---
    # Создать новое задание для предмета
    path('subject/<int:subject_id>/create-assignment/', views.create_assignment, name='create_assignment'),

    # Посмотреть все сданные работы по конкретному заданию
    path('assignment/<int:assignment_id>/submissions/', views.view_submissions, name='view_submissions'),

    # Выставить оценку за конкретную сданную работу (submission)
    path('submission/<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),
]