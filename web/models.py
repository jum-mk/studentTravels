from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


# User Management
class User(AbstractUser):
    USER_TYPE_CHOICES = [
        ('student', 'Student'),
        ('advertiser', 'Advertiser/Travel Agent'),
        ('moderator', 'Moderator'),
        ('management', 'Management'),
    ]

    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES)
    phone_number = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # For social auth
    oauth_provider = models.CharField(max_length=50, blank=True)
    oauth_id = models.CharField(max_length=255, blank=True)

    # Fix the related_name clash
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_set',
        blank=True,
        verbose_name='groups',
        help_text='The groups this user belongs to.'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_set',
        blank=True,
        verbose_name='user permissions',
        help_text='Specific permissions for this user.'
    )

    class Meta:
        db_table = 'users'


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    university = models.CharField(max_length=255)
    student_id = models.CharField(max_length=50)
    degree_type = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    location = models.CharField(max_length=255)
    age = models.IntegerField(validators=[MinValueValidator(16), MaxValueValidator(100)])

    class Meta:
        db_table = 'student_profiles'


class AdvertiserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='advertiser_profile')
    company_name = models.CharField(max_length=255)
    business_registration = models.CharField(max_length=100)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    address = models.TextField()

    class Meta:
        db_table = 'advertiser_profiles'


# Advertisement Management
class Advertisement(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('active', 'Active'),
        ('expired', 'Expired'),
    ]

    advertiser = models.ForeignKey(User, on_delete=models.CASCADE, related_name='advertisements')
    title = models.CharField(max_length=255)
    description = models.TextField()

    # Flight Information
    origin_city = models.CharField(max_length=100)
    destination_city = models.CharField(max_length=100)
    departure_date = models.DateTimeField()
    return_date = models.DateTimeField(null=True, blank=True)
    flight_duration = models.DurationField()

    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    discount_percentage = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])

    # Additional Information
    baggage_allowance = models.CharField(max_length=100)
    includes_accommodation = models.BooleanField(default=False)
    holiday_duration = models.IntegerField(null=True, blank=True,
                                           help_text="Duration in days if includes accommodation")

    # Status and Moderation
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_ads')
    rejection_feedback = models.TextField(blank=True)

    # Tracking
    view_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'advertisements'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'expires_at']),
            models.Index(fields=['origin_city', 'destination_city']),
            models.Index(fields=['price']),
            models.Index(fields=['departure_date']),
        ]


class AdvertisementImage(models.Model):
    advertisement = models.ForeignKey(Advertisement, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='advertisements/')
    caption = models.CharField(max_length=255, blank=True)
    order = models.IntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'advertisement_images'
        ordering = ['order']


# Booking Management
class Booking(models.Model):
    BOOKING_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    advertisement = models.ForeignKey(Advertisement, on_delete=models.CASCADE, related_name='bookings')
    booking_reference = models.CharField(max_length=20, unique=True)

    # Passenger Details
    passenger_count = models.IntegerField(validators=[MinValueValidator(1)])
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    # Status
    status = models.CharField(max_length=20, choices=BOOKING_STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, default='pending')

    # Timestamps
    booked_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'bookings'
        ordering = ['-booked_at']


# Communication
class Enquiry(models.Model):
    ENQUIRY_TYPE_CHOICES = [
        ('public', 'Public'),
        ('private', 'Private Message'),
    ]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enquiries')
    advertisement = models.ForeignKey(Advertisement, on_delete=models.CASCADE, related_name='enquiries')
    advertiser = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_enquiries')

    enquiry_type = models.CharField(max_length=10, choices=ENQUIRY_TYPE_CHOICES)
    subject = models.CharField(max_length=255)
    message = models.TextField()

    is_read = models.BooleanField(default=False)
    is_replied = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'enquiries'
        ordering = ['-created_at']


class EnquiryReply(models.Model):
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name='replies')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'enquiry_replies'
        ordering = ['created_at']


# Favorites
class Favorite(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    advertisement = models.ForeignKey(Advertisement, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'favorites'
        unique_together = ['student', 'advertisement']


# Analytics and Reporting
class AdvertisementView(models.Model):
    advertisement = models.ForeignKey(Advertisement, on_delete=models.CASCADE, related_name='views')
    viewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField()
    session_id = models.CharField(max_length=100)
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'advertisement_views'
        indexes = [
            models.Index(fields=['advertisement', 'viewed_at']),
        ]


class DailyStatistics(models.Model):
    date = models.DateField(unique=True)

    # User Statistics
    total_users = models.IntegerField(default=0)
    new_students = models.IntegerField(default=0)
    active_students = models.IntegerField(default=0)

    # Advertisement Statistics
    total_advertisements = models.IntegerField(default=0)
    new_advertisements = models.IntegerField(default=0)
    approved_advertisements = models.IntegerField(default=0)
    rejected_advertisements = models.IntegerField(default=0)

    # Engagement Statistics
    total_views = models.IntegerField(default=0)
    total_bookings = models.IntegerField(default=0)
    total_enquiries = models.IntegerField(default=0)

    # Revenue Statistics
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'daily_statistics'
        ordering = ['-date']


class UniversityStatistics(models.Model):
    university_name = models.CharField(max_length=255)
    date = models.DateField()

    student_count = models.IntegerField(default=0)
    booking_count = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        db_table = 'university_statistics'
        unique_together = ['university_name', 'date']
        ordering = ['-date', 'university_name']
