from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Group(models.Model):
    name = models.CharField('Название группы', max_length=50)

    class Meta:
        verbose_name = 'Группа'
        verbose_name_plural = 'Группы'

    def __str__(self):
        return self.name


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Группа')
    is_teacher = models.BooleanField('Это преподаватель?', default=False)

    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({'Преподаватель' if self.is_teacher else 'Студент'})"


class Subject(models.Model):
    title = models.CharField('Название предмета', max_length=100)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'profile__is_teacher': True},
                                verbose_name='Преподаватель')

    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'

    def __str__(self):
        return self.title


class Assignment(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='assignments', verbose_name='Предмет')
    title = models.CharField('Название домашки', max_length=200)
    description = models.TextField('Описание задания')
    groups = models.ManyToManyField(Group, verbose_name='Группы', help_text="Для каких групп предназначено задание")

    deadline = models.DateTimeField('Дедлайн', null=True, blank=True)
    allow_late_submissions = models.BooleanField('Разрешить сдачу после дедлайна', default=False)

    class Meta:
        verbose_name = 'Домашнее задание'
        verbose_name_plural = 'Домашние задания'

    def __str__(self):
        return f"{self.subject.title}: {self.title}"

    @property
    def is_past_due(self):
        if self.deadline and timezone.now() > self.deadline:
            return True
        return False

    @property
    def can_submit(self):
        if self.allow_late_submissions:
            return True
        return not self.is_past_due


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions',
                                   verbose_name='Задание')
    student = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Студент')

    github_url = models.URLField('Github репо')
    demo_url = models.URLField('Pythonanywhere демо', blank=True, null=True)
    expected_score = models.IntegerField('Ожидаемая оценка (0-100)')
    comment = models.TextField('Комментарий студента', blank=True)

    teacher_grade = models.IntegerField('Оценка преподавателя', null=True, blank=True)
    teacher_comment = models.TextField('Комментарий преподавателя', blank=True)
    submitted_at = models.DateTimeField('Время сдачи', auto_now_add=True)

    class Meta:
        verbose_name = 'Сданная работа'
        verbose_name_plural = 'Сданные работы'

    def __str__(self):
        return f"{self.student.username} - {self.assignment.title}"