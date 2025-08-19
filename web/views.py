# views.py

import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Sum, F
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from .forms import *  # We'll need to create forms separately


# Authentication Views
class RegisterView(CreateView):
    model = User
    template_name = 'auth/register.html'
    form_class = StudentRegistrationForm
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.user_type = 'student'
        user.save()

        # Create student profile
        StudentProfile.objects.create(
            user=user,
            university=form.cleaned_data['university'],
            student_id=form.cleaned_data['student_id'],
            degree_type=form.cleaned_data['degree_type'],
            date_of_birth=form.cleaned_data['date_of_birth'],
            location=form.cleaned_data['location'],
            age=form.cleaned_data['age']
        )

        messages.success(self.request, 'Registration successful! Please login.')
        return super().form_valid(form)


@login_required
def social_auth_callback(request):
    """Handle OAuth callbacks from Facebook/Google"""
    # Implementation depends on OAuth library used
    pass


# Student Views
class AdvertisementListView(ListView):
    model = Advertisement
    template_name = 'advertisements/list.html'
    context_object_name = 'advertisements'
    paginate_by = 12

    def get_queryset(self):
        queryset = Advertisement.objects.filter(
            status='approved',
            expires_at__gt=timezone.now()
        ).select_related('advertiser').prefetch_related('images')

        # Search filters
        origin = self.request.GET.get('origin')
        destination = self.request.GET.get('destination')
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')
        departure_date = self.request.GET.get('departure_date')

        if origin:
            queryset = queryset.filter(origin_city__icontains=origin)
        if destination:
            queryset = queryset.filter(destination_city__icontains=destination)
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        if departure_date:
            queryset = queryset.filter(departure_date__date=departure_date)

        # Sorting
        sort_by = self.request.GET.get('sort', '-created_at')
        if sort_by == 'price_low':
            queryset = queryset.order_by('price')
        elif sort_by == 'price_high':
            queryset = queryset.order_by('-price')
        elif sort_by == 'date':
            queryset = queryset.order_by('departure_date')

        return queryset


class AdvertisementDetailView(DetailView):
    model = Advertisement
    template_name = 'advertisements/detail.html'
    context_object_name = 'advertisement'

    def get_object(self):
        obj = super().get_object()

        # Track view
        if self.request.user.is_authenticated:
            AdvertisementView.objects.create(
                advertisement=obj,
                viewer=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR'),
                session_id=self.request.session.session_key or ''
            )
            obj.view_count = F('view_count') + 1
            obj.save(update_fields=['view_count'])

        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context['is_favorited'] = Favorite.objects.filter(
                student=self.request.user,
                advertisement=self.object
            ).exists()
        return context


@login_required
def toggle_favorite(request, pk):
    advertisement = get_object_or_404(Advertisement, pk=pk)
    favorite, created = Favorite.objects.get_or_create(
        student=request.user,
        advertisement=advertisement
    )

    if not created:
        favorite.delete()
        favorited = False
    else:
        favorited = True

    return JsonResponse({'favorited': favorited})


@login_required
def create_booking(request, pk):
    advertisement = get_object_or_404(Advertisement, pk=pk, status='approved')

    if request.method == 'POST':
        passenger_count = int(request.POST.get('passenger_count', 1))
        total_price = advertisement.price * passenger_count

        # Generate unique booking reference
        booking_ref = f"BK{timezone.now().strftime('%Y%m%d%H%M%S')}{request.user.id}"

        booking = Booking.objects.create(
            student=request.user,
            advertisement=advertisement,
            booking_reference=booking_ref,
            passenger_count=passenger_count,
            total_price=total_price
        )

        messages.success(request, f'Booking created! Reference: {booking_ref}')
        return redirect('booking_detail', pk=booking.pk)

    return render(request, 'bookings/create.html', {'advertisement': advertisement})


class StudentBookingListView(LoginRequiredMixin, ListView):
    model = Booking
    template_name = 'bookings/student_list.html'
    context_object_name = 'bookings'

    def get_queryset(self):
        return Booking.objects.filter(
            student=self.request.user
        ).select_related('advertisement')


# Enquiry Views
@login_required
def create_enquiry(request, ad_id):
    advertisement = get_object_or_404(Advertisement, pk=ad_id)

    if request.method == 'POST':
        enquiry_type = request.POST.get('enquiry_type', 'private')

        enquiry = Enquiry.objects.create(
            student=request.user,
            advertisement=advertisement,
            advertiser=advertisement.advertiser,
            enquiry_type=enquiry_type,
            subject=request.POST.get('subject'),
            message=request.POST.get('message')
        )

        messages.success(request, 'Enquiry sent successfully!')
        return redirect('advertisement_detail', pk=ad_id)

    return render(request, 'enquiries/create.html', {'advertisement': advertisement})


# Advertiser Views
class AdvertiserMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.user_type == 'advertiser'


class AdvertiserDashboardView(LoginRequiredMixin, AdvertiserMixin, View):
    def get(self, request):
        ads = Advertisement.objects.all().filter(advertiser=request.user)

        stats = {
            'total_ads': ads.count(),
            'active_ads': ads.filter(status='approved').count(),
            'pending_ads': ads.filter(status='pending').count(),
            'total_views': ads.aggregate(Sum('view_count'))['view_count__sum'] or 0,
            'total_bookings': Booking.objects.filter(advertisement__in=ads).count(),
            'total_enquiries': Enquiry.objects.filter(advertiser=request.user).count(),
            'advertisements': ads
        }

        return render(request, 'advertiser/dashboard.html', {'stats': stats})


class AdvertisementCreateView(LoginRequiredMixin, AdvertiserMixin, CreateView):
    model = Advertisement
    template_name = 'advertiser/ad_form.html'
    form_class = AdvertisementForm

    def form_valid(self, form):
        form.instance.advertiser = self.request.user

        # Handle the action (save as draft or submit for review)
        action = self.request.POST.get('action', 'save')
        if action == 'submit':
            form.instance.status = 'pending'
            form.instance.submitted_at = timezone.now()
        else:
            form.instance.status = 'draft'

        response = super().form_valid(form)

        # Handle image uploads
        images = self.request.FILES.getlist('images')
        for index, image in enumerate(images):
            AdvertisementImage.objects.create(
                advertisement=self.object,
                image=image,
                order=index
            )

        if action == 'submit':
            messages.success(self.request, 'Advertisement submitted for review!')
        else:
            messages.success(self.request, 'Advertisement saved as draft!')

        return response

    def get_success_url(self):
        return reverse_lazy('advertiser_dashboard')


class AdvertisementUpdateView(LoginRequiredMixin, AdvertiserMixin, UpdateView):
    model = Advertisement
    template_name = 'advertiser/ad_form.html'
    form_class = AdvertisementForm

    def get_queryset(self):
        return Advertisement.objects.filter(advertiser=self.request.user)

    def form_valid(self, form):
        # Handle the action (save as draft or submit for review)
        action = self.request.POST.get('action', 'save')
        if action == 'submit' and form.instance.status in ['draft', 'rejected']:
            form.instance.status = 'pending'
            form.instance.submitted_at = timezone.now()
            form.instance.rejection_feedback = ''  # Clear previous feedback

        response = super().form_valid(form)

        # Handle image deletions
        delete_images = self.request.POST.getlist('delete_images')
        if delete_images:
            AdvertisementImage.objects.filter(
                id__in=delete_images,
                advertisement=self.object
            ).delete()

        # Handle new image uploads
        images = self.request.FILES.getlist('images')
        if images:
            # Get the highest order number
            max_order = self.object.images.aggregate(
                max_order=models.Max('order')
            )['max_order'] or 0

            for index, image in enumerate(images):
                AdvertisementImage.objects.create(
                    advertisement=self.object,
                    image=image,
                    order=max_order + index + 1
                )

        if action == 'submit':
            messages.success(self.request, 'Advertisement submitted for review!')
        else:
            messages.success(self.request, 'Advertisement updated successfully!')

        return response

    def get_success_url(self):
        return reverse_lazy('advertiser_dashboard')


@login_required
def submit_for_review(request, pk):
    advertisement = get_object_or_404(Advertisement, pk=pk, advertiser=request.user)

    if advertisement.status == 'draft':
        advertisement.status = 'pending'
        advertisement.submitted_at = timezone.now()
        advertisement.save()
        messages.success(request, 'Advertisement submitted for review.')

    return redirect('advertiser_dashboard')


class AdvertiserEnquiryListView(LoginRequiredMixin, AdvertiserMixin, ListView):
    model = Enquiry
    template_name = 'advertiser/enquiries.html'
    context_object_name = 'enquiries'

    def get_queryset(self):
        return Enquiry.objects.filter(
            advertiser=self.request.user
        ).select_related('student', 'advertisement')


@login_required
def reply_to_enquiry(request, pk):
    enquiry = get_object_or_404(Enquiry, pk=pk, advertiser=request.user)

    if request.method == 'POST':
        EnquiryReply.objects.create(
            enquiry=enquiry,
            sender=request.user,
            message=request.POST.get('message')
        )

        enquiry.is_replied = True
        enquiry.save()

        messages.success(request, 'Reply sent successfully!')
        return redirect('advertiser_enquiries')

    return render(request, 'advertiser/reply_enquiry.html', {'enquiry': enquiry})


# Moderator Views
class ModeratorMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.user_type == 'moderator'


class PendingAdvertisementsView(LoginRequiredMixin, ModeratorMixin, ListView):
    model = Advertisement
    template_name = 'moderator/pending_ads.html'
    context_object_name = 'advertisements'

    def get_queryset(self):
        return Advertisement.objects.filter(
            status='pending'
        ).select_related('advertiser').order_by('submitted_at')


class MyAdvertisementsView(LoginRequiredMixin, AdvertiserMixin, ListView):
    model = Advertisement
    template_name = 'advertiser/my_ads.html'
    context_object_name = 'advertisements'

    def get_queryset(self):
        return Advertisement.objects.filter(advertiser=self.request.user).select_related('advertiser').order_by(
            '-created_at')


@login_required
def review_advertisement(request, pk):
    if request.user.user_type != 'moderator':
        return redirect('home')

    advertisement = get_object_or_404(Advertisement, pk=pk, status='pending')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'approve':
            advertisement.status = 'approved'
            advertisement.reviewed_by = request.user
            advertisement.reviewed_at = timezone.now()
            messages.success(request, 'Advertisement approved.')

        elif action == 'reject':
            advertisement.status = 'rejected'
            advertisement.reviewed_by = request.user
            advertisement.reviewed_at = timezone.now()
            advertisement.rejection_feedback = request.POST.get('feedback', '')
            messages.success(request, 'Advertisement rejected.')

        advertisement.save()
        return redirect('pending_advertisements')

    return render(request, 'moderator/review_ad.html', {'advertisement': advertisement})


# Management Views
class ManagementMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.user_type == 'management'


class ManagementDashboardView(LoginRequiredMixin, ManagementMixin, View):
    def get(self, request):
        today = timezone.now().date()

        # Get or create today's statistics
        stats, created = DailyStatistics.objects.get_or_create(
            date=today,
            defaults={
                'total_users': User.objects.count(),
                'new_students': User.objects.filter(
                    user_type='student',
                    created_at__date=today
                ).count(),
                'total_advertisements': Advertisement.objects.count(),
                'new_advertisements': Advertisement.objects.filter(
                    created_at__date=today
                ).count(),
                'total_views': AdvertisementView.objects.filter(
                    viewed_at__date=today
                ).count(),
                'total_bookings': Booking.objects.filter(
                    booked_at__date=today
                ).count(),
                'total_revenue': Booking.objects.filter(
                    booked_at__date=today,
                    status='confirmed'
                ).aggregate(Sum('total_price'))['total_price__sum'] or 0
            }
        )

        # University statistics
        uni_stats = UniversityStatistics.objects.filter(
            date=today
        ).order_by('-booking_count')[:10]

        # Historical data for charts
        historical = DailyStatistics.objects.filter(
            date__gte=today - timedelta(days=30)
        ).order_by('date')

        context = {
            'today_stats': stats,
            'uni_stats': uni_stats,
            'historical': historical
        }

        return render(request, 'management/dashboard.html', context)


@login_required
def export_report(request, report_type):
    if request.user.user_type != 'management':
        return redirect('home')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report_{timezone.now().date()}.csv"'

    writer = csv.writer(response)

    if report_type == 'bookings':
        writer.writerow(['Booking Ref', 'Student', 'Advertisement', 'Date', 'Status', 'Amount'])
        bookings = Booking.objects.select_related('student', 'advertisement')
        for booking in bookings:
            writer.writerow([
                booking.booking_reference,
                booking.student.username,
                booking.advertisement.title,
                booking.booked_at,
                booking.status,
                booking.total_price
            ])

    elif report_type == 'advertisements':
        writer.writerow(['Title', 'Advertiser', 'Status', 'Views', 'Bookings', 'Created'])
        ads = Advertisement.objects.annotate(
            booking_count=Count('bookings')
        ).select_related('advertiser')
        for ad in ads:
            writer.writerow([
                ad.title,
                ad.advertiser.username,
                ad.status,
                ad.view_count,
                ad.booking_count,
                ad.created_at
            ])

    elif report_type == 'users':
        writer.writerow(['Username', 'Type', 'University', 'Location', 'Joined', 'Bookings'])
        students = User.objects.filter(user_type='student').annotate(
            booking_count=Count('bookings')
        ).select_related('student_profile')
        for student in students:
            profile = getattr(student, 'student_profile', None)
            writer.writerow([
                student.username,
                student.user_type,
                profile.university if profile else '',
                profile.location if profile else '',
                student.created_at,
                student.booking_count
            ])

    return response


def booking_detail(request, pk):
    """View to display booking details for a student."""
    booking = get_object_or_404(Booking, pk=pk, student=request.user)

    if request.method == 'POST':
        # Handle cancellation
        if booking.status == 'pending':
            booking.status = 'cancelled'
            booking.cancelled_at = timezone.now()
            booking.save()
            messages.success(request, 'Booking cancelled successfully.')
            return redirect('student_bookings')

    return render(request, 'bookings/detail.html', {'booking': booking})


def quick_review_action(request, pk):
    if request.user.user_type != 'moderator':
        return redirect('home')
    advertisement = get_object_or_404(Advertisement, pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            advertisement.status = 'approved'
            advertisement.reviewed_by = request.user
            advertisement.reviewed_at = timezone.now()
            messages.success(request, 'Advertisement approved.')
        elif action == 'reject':
            advertisement.status = 'rejected'
            advertisement.reviewed_by = request.user
            advertisement.reviewed_at = timezone.now()
            advertisement.rejection_feedback = request.POST.get('feedback', '')
            messages.success(request, 'Advertisement rejected.')
        advertisement.save()
        return redirect('pending_advertisements')


def logout_view(request):
    """Custom logout view to redirect to home page after logout."""
    from django.contrib.auth import logout
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


def favourite_ads(request):
    """View to list favorite advertisements of the logged-in user."""
    if not request.user.is_authenticated:
        return redirect('login')

    favorites = Favorite.objects.filter(student=request.user).select_related('advertisement')
    return render(request, 'favorites/list.html', {'favorites': favorites})


def advertisement_detail(request, pk):
    """View to display advertisement details."""
    advertisement = get_object_or_404(Advertisement, pk=pk, status='approved')
    if request.method == 'POST':
        # Handle booking creation
        return create_booking(request, pk)

    context = {
        'advertisement': advertisement,
        'is_favorited': Favorite.objects.filter(student=request.user, advertisement=advertisement).exists()
    }
    return render(request, 'advertisements/detail.html', context)


def create_enquiry(request, ad_id):
    """View to create an enquiry for an advertisement."""
    advertisement = get_object_or_404(Advertisement, pk=ad_id)

    if request.method == 'POST':
        form = EnquiryForm(request.POST)
        if form.is_valid():
            enquiry = form.save(commit=False)
            enquiry.student = request.user
            enquiry.advertisement = advertisement
            enquiry.advertiser = advertisement.advertiser
            enquiry.save()
            messages.success(request, 'Enquiry sent successfully!')
            return redirect('advertisement_detail', pk=ad_id)
    else:
        form = EnquiryForm()

    return render(request, 'enquiries/create.html', {'form': form, 'advertisement': advertisement})
