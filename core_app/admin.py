import json
from django.contrib import admin, messages
from django.urls import path
from django.http import HttpResponse, HttpResponseRedirect
from django.template import Template, RequestContext
from django.utils.safestring import mark_safe
from django.contrib.auth.models import User

from .models import Group, Profile, Subject, Assignment, Submission


# ==========================================
# БАЗОВЫЕ МОДЕЛИ
# ==========================================

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'teacher')
    list_filter = ('teacher',)
    search_fields = ('title', 'teacher__username', 'teacher__first_name', 'teacher__last_name')


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'deadline', 'allow_late_submissions')
    list_filter = ('subject', 'allow_late_submissions', 'deadline')
    search_fields = ('title', 'description')
    # Удобный виджет для выбора нескольких групп в админке:
    filter_horizontal = ('groups',)


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('assignment', 'student', 'expected_score', 'teacher_grade', 'submitted_at')
    list_filter = ('assignment', 'submitted_at')
    search_fields = ('student__username', 'student__first_name', 'student__last_name', 'assignment__title')
    readonly_fields = ('submitted_at',)


# ==========================================
# ПРОФИЛИ И ИМПОРТ ИЗ JSON
# ==========================================

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'group', 'is_teacher')
    list_filter = ('is_teacher', 'group')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')

    def get_urls(self):
        """Добавляем скрытый роут (URL) для страницы загрузки файла"""
        urls = super().get_urls()
        custom_urls = [
            path('import-json/', self.admin_site.admin_view(self.import_json_view), name='profile_import_json'),
        ]
        return custom_urls + urls

    def changelist_view(self, request, extra_context=None):
        """Хак: добавляем ссылку на импорт прямо над таблицей профилей без HTML-шаблона"""
        if not request.GET:  # Показываем только на главной странице списка (скрываем при поиске)
            link = mark_safe(
                '<a href="import-json/" style="color: #417690; text-decoration: underline; font-size: 14px;">'
                '<b><i class="bi bi-cloud-upload"></i> Загрузить студентов из JSON (Импорт)</b>'
                '</a>'
            )
            messages.info(request, link)
        return super().changelist_view(request, extra_context=extra_context)

    def import_json_view(self, request):
        """Вьюха для обработки формы. Написана полностью без внешних HTML-файлов."""
        if request.method == "POST":
            json_file = request.FILES.get('json_file')
            if not json_file:
                messages.error(request, "Файл не был загружен.")
                return HttpResponseRedirect("../")

            try:
                data = json.load(json_file)
                created_count = 0
                skipped_count = 0

                for item in data:
                    username = item.get('username')
                    group_name = item.get('group')
                    password = item.get('password')  # <-- БЕРЕМ ПАРОЛЬ ИЗ JSON

                    # Пропускаем запись, если нет обязательных полей
                    if not username or not group_name or not password:
                        continue

                    # Находим или создаем группу (если её еще нет в базе)
                    group, _ = Group.objects.get_or_create(name=group_name)

                    # Создаем пользователя
                    user, created = User.objects.get_or_create(username=username)
                    if created:
                        user.first_name = item.get('first_name', '')
                        user.last_name = item.get('last_name', '')
                        user.set_password(password)  # Обязательно хэшируем пароль из JSON!
                        user.save()

                        # Привязываем профиль к пользователю
                        Profile.objects.create(user=user, group=group, is_teacher=False)
                        created_count += 1
                    else:
                        skipped_count += 1

                messages.success(request,
                                 f"Успешно создано: {created_count} студентов. Пропущено (уже существуют): {skipped_count}.")
                return HttpResponseRedirect("../")  # Возврат обратно в админку к списку профилей

            except json.JSONDecodeError:
                messages.error(request,
                               "Ошибка: Файл имеет неверный формат JSON. Проверьте синтаксис (запятые, кавычки).")
                return HttpResponseRedirect("../")
            except Exception as e:
                messages.error(request, f"Произошла непредвиденная ошибка: {str(e)}")
                return HttpResponseRedirect("../")

        # Если это GET-запрос: рендерим HTML-форму прямо из строки Python
        html_template = """
        {% extends "admin/base_site.html" %}
        {% block content %}
        <div style="background: #fff; padding: 30px; border-radius: 8px; max-width: 600px; box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
            <h2 style="margin-top: 0;">Импорт студентов из JSON</h2>
            <p style="color: #666;">JSON должен содержать список объектов с полями: <br><b style="color:#000; font-family: monospace;">username, first_name, last_name, group, password</b>.</p>

            <form method="POST" enctype="multipart/form-data" style="margin-top: 20px;">
                {% csrf_token %}
                <div style="margin-bottom: 20px;">
                    <input type="file" name="json_file" accept=".json" required style="border: 1px solid #ccc; padding: 10px; width: 100%; border-radius: 4px;">
                </div>
                <div style="display: flex; gap: 10px;">
                    <button type="submit" style="background: #417690; color: white; padding: 10px 20px; border: none; cursor: pointer; border-radius: 4px; font-weight: bold;">
                        Загрузить файл
                    </button>
                    <a href="../" style="padding: 10px 20px; text-decoration: none; color: #417690; border: 1px solid #417690; border-radius: 4px; text-align: center;">Отмена</a>
                </div>
            </form>
        </div>
        {% endblock %}
        """

        # Интегрируем нашу сырую HTML строку в базовый контекст админки
        template = Template(html_template)
        context = dict(self.admin_site.each_context(request))
        return HttpResponse(template.render(RequestContext(request, context)))