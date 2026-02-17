from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Assignment, Submission, Subject
from .forms import AssignmentForm


# ==========================================
# АВТОРИЗАЦИЯ
# ==========================================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    error_msg = None
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')

        user = authenticate(request, username=u, password=p)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            error_msg = "Неверный логин или пароль."

    return render(request, 'studwork/login.html', {'error': error_msg})


def logout_view(request):
    logout(request)
    return redirect('login')


# ==========================================
# ОСНОВНЫЕ ПАНЕЛИ (ДАШБОРДЫ)
# ==========================================

@login_required(login_url='login')
def dashboard(request):
    """Единая точка входа, разделяющая интерфейсы студента и преподавателя"""
    profile = getattr(request.user, 'profile', None)

    if profile and profile.is_teacher:
        subjects = Subject.objects.filter(teacher=request.user).prefetch_related('assignments')
        return render(request, 'studwork/teacher_dash.html', {'subjects': subjects})
    else:
        if profile and profile.group:
            assignments = Assignment.objects.filter(groups=profile.group).order_by('-deadline')
            submissions = Submission.objects.filter(student=request.user)
            submitted_assignment_ids = submissions.values_list('assignment_id', flat=True)
        else:
            assignments = []
            submitted_assignment_ids = []

        context = {
            'assignments': assignments,
            'submitted_assignment_ids': submitted_assignment_ids,
        }
        return render(request, 'studwork/student_dash.html', context)


# ==========================================
# ДЕЙСТВИЯ СТУДЕНТА
# ==========================================

@login_required(login_url='login')
def submit_assignment(request, assignment_id):
    """Сдача работы студентом (с учетом дедлайнов)"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    existing_sub = Submission.objects.filter(assignment=assignment, student=request.user).first()

    can_submit = assignment.can_submit

    if request.method == 'POST':
        if not can_submit:
            return redirect('dashboard')

        github_url = request.POST.get('github_url')
        demo_url = request.POST.get('demo_url', '')
        expected_score = request.POST.get('expected_score')
        comment = request.POST.get('comment', '')

        if existing_sub:
            existing_sub.github_url = github_url
            existing_sub.demo_url = demo_url
            existing_sub.expected_score = expected_score
            existing_sub.comment = comment
            existing_sub.save()
        else:
            Submission.objects.create(
                assignment=assignment,
                student=request.user,
                github_url=github_url,
                demo_url=demo_url,
                expected_score=expected_score,
                comment=comment
            )
        return redirect('dashboard')

    context = {
        'assignment': assignment,
        'existing_sub': existing_sub,
        'can_submit': can_submit,
    }
    return render(request, 'studwork/submit.html', context)


# ==========================================
# ДЕЙСТВИЯ ПРЕПОДАВАТЕЛЯ
# ==========================================

@login_required(login_url='login')
def create_assignment(request, subject_id):
    """Создание нового домашнего задания преподавателем"""
    profile = getattr(request.user, 'profile', None)
    if not profile or not profile.is_teacher:
        raise PermissionDenied("Доступ запрещен. Вы не преподаватель.")

    subject = get_object_or_404(Subject, id=subject_id, teacher=request.user)

    if request.method == 'POST':
        form = AssignmentForm(request.POST)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.subject = subject
            assignment.save()
            form.save_m2m()
            return redirect('dashboard')
    else:
        form = AssignmentForm()

    return render(request, 'studwork/create_assignment.html', {'form': form, 'subject': subject})


@login_required(login_url='login')
def view_submissions(request, assignment_id):
    """Просмотр списка всех сдач по конкретному заданию (только для преподавателя)"""
    profile = getattr(request.user, 'profile', None)
    if not profile or not profile.is_teacher:
        raise PermissionDenied("Доступ запрещен.")

    # Проверяем, что задание относится к предмету этого преподавателя
    assignment = get_object_or_404(Assignment, id=assignment_id, subject__teacher=request.user)

    # Получаем все сданные работы для этого задания
    submissions = Submission.objects.filter(assignment=assignment).select_related('student', 'student__profile__group')

    context = {
        'assignment': assignment,
        'submissions': submissions
    }
    return render(request, 'studwork/view_submissions.html', context)


@login_required(login_url='login')
def grade_submission(request, submission_id):
    """Оценка конкретной работы студента преподавателем"""
    profile = getattr(request.user, 'profile', None)
    if not profile or not profile.is_teacher:
        raise PermissionDenied("Доступ запрещен.")

    # Получаем работу
    submission = get_object_or_404(Submission, id=submission_id)

    # Защита: преподаватель может оценивать только работы по своим предметам
    if submission.assignment.subject.teacher != request.user:
        raise PermissionDenied("Вы не можете оценивать чужие работы.")

    if request.method == 'POST':
        grade = request.POST.get('teacher_grade')
        comment = request.POST.get('teacher_comment', '')

        if grade and grade.isdigit():
            submission.teacher_grade = int(grade)

        submission.teacher_comment = comment
        submission.save()

        # Возвращаем препода обратно к списку всех работ по этому заданию
        return redirect('view_submissions', assignment_id=submission.assignment.id)

    context = {
        'submission': submission,
    }
    return render(request, 'studwork/grade_submission.html', context)