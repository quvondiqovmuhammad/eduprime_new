from django import forms
from .models import AttestatsiyaTest, AttestatsiyaQuestion, AttestatsiyaAnswer, AttestatsiyaLesson

class AttestatsiyaTestForm(forms.ModelForm):
    subject_name = forms.ChoiceField(
        choices=[], 
        required=True, 
        label="Fan",
        widget=forms.Select(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500'})
    )

    class Meta:
        model = AttestatsiyaTest
        fields = ['title', 'subject_name', 'description', 'price', 'time_limit', 'status', 'cover_image', 'youtube_link']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500'}),
            'description': forms.Textarea(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500', 'rows': 4}),
            'price': forms.NumberInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500', 'placeholder': '0.00'}),
            'time_limit': forms.NumberInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500'}),
            'status': forms.Select(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500'}),
            'cover_image': forms.FileInput(attrs={'class': 'w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100'}),
            'youtube_link': forms.URLInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500', 'placeholder': 'https://youtube.com/...'}),
        }

    def __init__(self, *args, **kwargs):
        self.teacher = kwargs.pop('teacher', None)
        super().__init__(*args, **kwargs)

        if self.teacher and hasattr(self.teacher, 'teacher_profile'):
            # Load single subject from TeacherProfile
            subject = self.teacher.teacher_profile.subject
            if subject:
                self.fields['subject_name'].choices = [(subject, subject)]
                self.fields['subject_name'].initial = subject
            else:
                self.fields['subject_name'].choices = [('', 'Fan kiritilmagan (Adminga murojaat qiling)')]
        else:
            self.fields['subject_name'].choices = [('', 'Fan kiritilmagan (Adminga murojaat qiling)')]

    def clean_cover_image(self):
        image = self.cleaned_data.get('cover_image')
        if image:
            if not image.content_type.startswith('image/'):
                raise forms.ValidationError("Faqat rasm fayllari (JPEG, PNG, WEBP) yuklash mumkin.")
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Rasm hajmi 5MB dan oshmasligi kerak.")
        return image

class AttestatsiyaQuestionForm(forms.ModelForm):
    class Meta:
        model = AttestatsiyaQuestion
        fields = ['text', 'image', 'order']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500', 'rows': 3, 'placeholder': 'Savol matnini kiriting...'}),
            'order': forms.NumberInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500'}),
            'image': forms.FileInput(attrs={'class': 'w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100'}),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            if not image.content_type.startswith('image/'):
                raise forms.ValidationError("Faqat rasm fayllari (JPEG, PNG, WEBP) yuklash mumkin.")
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Rasm hajmi 5MB dan oshmasligi kerak.")
        return image

class AttestatsiyaAnswerForm(forms.ModelForm):
    class Meta:
        model = AttestatsiyaAnswer
        fields = ['text', 'is_correct']
        widgets = {
            'text': forms.TextInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500', 'placeholder': 'Variant matni...'}),
            'is_correct': forms.CheckboxInput(attrs={'class': 'w-5 h-5 text-indigo-600 rounded border-gray-300 focus:ring-indigo-500 cursor-pointer'}),
        }

# Bitta savolga 4 ta javob qo'shish uchun FormSet
AnswerFormSet = forms.inlineformset_factory(
    AttestatsiyaQuestion, AttestatsiyaAnswer, form=AttestatsiyaAnswerForm,
    extra=4, max_num=4, can_delete=False
)

class AttestatsiyaLessonForm(forms.ModelForm):
    class Meta:
        model = AttestatsiyaLesson
        fields = ['title', 'video']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full rounded-lg border-gray-300 focus:border-indigo-500 focus:ring-indigo-500', 'placeholder': 'Dars nomi...'}),
            'video': forms.FileInput(attrs={'class': 'w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100'}),
        }
