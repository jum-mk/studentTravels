from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import *


class StudentRegistrationForm(UserCreationForm):
    # Additional fields for student profile
    university = forms.CharField(max_length=255, required=True)
    student_id = forms.CharField(max_length=50, required=True)
    degree_type = forms.CharField(max_length=100, required=True)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    location = forms.CharField(max_length=255, required=True)
    age = forms.IntegerField(min_value=16, max_value=100)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password1', 'password2',
                  'university', 'student_id', 'degree_type', 'date_of_birth', 'location', 'age']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'


class AdvertisementForm(forms.ModelForm):
    class Meta:
        model = Advertisement
        fields = ['title', 'description', 'origin_city', 'destination_city',
                  'departure_date', 'return_date', 'flight_duration', 'price',
                  'discount_percentage', 'baggage_allowance', 'includes_accommodation',
                  'holiday_duration', 'expires_at']

        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'origin_city': forms.TextInput(attrs={'class': 'form-control'}),
            'destination_city': forms.TextInput(attrs={'class': 'form-control'}),
            'departure_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'return_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'flight_duration': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'HH:MM:SS'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'discount_percentage': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'baggage_allowance': forms.TextInput(attrs={'class': 'form-control'}),
            'includes_accommodation': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'holiday_duration': forms.NumberInput(attrs={'class': 'form-control'}),
            'expires_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        departure_date = cleaned_data.get('departure_date')
        return_date = cleaned_data.get('return_date')
        includes_accommodation = cleaned_data.get('includes_accommodation')
        holiday_duration = cleaned_data.get('holiday_duration')

        if departure_date and return_date:
            if return_date <= departure_date:
                raise forms.ValidationError('Return date must be after departure date.')

        if includes_accommodation and not holiday_duration:
            raise forms.ValidationError('Holiday duration is required when accommodation is included.')

        return cleaned_data


class AdvertisementImageForm(forms.ModelForm):
    class Meta:
        model = AdvertisementImage
        fields = ['image', 'caption', 'order']
        widgets = {
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'caption': forms.TextInput(attrs={'class': 'form-control'}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
        }


AdvertisementImageFormSet = forms.inlineformset_factory(
    Advertisement, AdvertisementImage,
    form=AdvertisementImageForm,
    extra=3,
    can_delete=True
)


class EnquiryForm(forms.ModelForm):
    class Meta:
        model = Enquiry
        fields = ['enquiry_type', 'subject', 'message']
        widgets = {
            'enquiry_type': forms.Select(attrs={'class': 'form-control'}),
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }


class EnquiryReplyForm(forms.ModelForm):
    class Meta:
        model = EnquiryReply
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['passenger_count']
        widgets = {
            'passenger_count': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }


class AdvertisementFilterForm(forms.Form):
    origin = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'From'})
    )
    destination = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'To'})
    )
    min_price = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Min Price'})
    )
    max_price = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Max Price'})
    )
    departure_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    sort = forms.ChoiceField(
        choices=[
            ('-created_at', 'Latest'),
            ('price_low', 'Price: Low to High'),
            ('price_high', 'Price: High to Low'),
            ('date', 'Departure Date'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class ModerationForm(forms.Form):
    action = forms.ChoiceField(
        choices=[
            ('approve', 'Approve'),
            ('reject', 'Reject'),
        ],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    feedback = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Feedback for rejection (required if rejecting)'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get('action')
        feedback = cleaned_data.get('feedback')

        if action == 'reject' and not feedback:
            raise forms.ValidationError('Feedback is required when rejecting an advertisement.')

        return cleaned_data
