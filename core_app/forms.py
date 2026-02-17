# studwork/forms.py
from django import forms
from .models import Assignment


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        # Поле subject мы не включаем, так как подставим его автоматически во view
        fields = ['title', 'description', 'groups', 'deadline', 'allow_late_submissions']

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: Лабораторная работа №1'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Опишите задачу подробнее...'
            }),
            'groups': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'help_text': 'Зажмите Ctrl (или Cmd), чтобы выбрать несколько групп.'
            }),
            'deadline': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'  # Нативный HTML5 календарь
            }),
            'allow_late_submissions': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }