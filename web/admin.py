# admin.py

from django.contrib import admin

from .models import (
    StudentProfile, AdvertiserProfile,
    Advertisement, AdvertisementImage, Booking,
    Enquiry, EnquiryReply, DailyStatistics, UniversityStatistics
)


# Unregister the default User model admin if you are using a custom one
# This step is not always necessary but is good practice.


# Inlines provide a way to edit related models on the same page as the parent model.

# -----------------------------------------------------------------------------
# Inlines for the User Admin
# -----------------------------------------------------------------------------

class StudentProfileInline(admin.StackedInline):
    """
    Allows editing the StudentProfile directly within the User admin page.
    'StackedInline' provides a more spacious editing layout.
    """
    model = StudentProfile
    can_delete = False  # A user must have a profile, so we prevent deletion.
    verbose_name_plural = 'Student Profile'
    fk_name = 'user'


class AdvertiserProfileInline(admin.StackedInline):
    """
    Allows editing the AdvertiserProfile directly within the User admin page.
    """
    model = AdvertiserProfile
    can_delete = False
    verbose_name_plural = 'Advertiser Profile'
    fk_name = 'user'


# -----------------------------------------------------------------------------
# Inlines for the Advertisement Admin
# -----------------------------------------------------------------------------

class AdvertisementImageInline(admin.TabularInline):
    """
    Allows managing multiple AdvertisementImages in a compact table format
    within the Advertisement admin page.
    """
    model = AdvertisementImage
    extra = 1  # Show one empty slot for a new image by default.
    ordering = ('order',)


class BookingInline(admin.TabularInline):
    """
    Shows a list of bookings related to an advertisement.
    This inline is made read-only to prevent accidental changes here;
    bookings should be managed from their own dedicated admin view.
    """
    model = Booking
    extra = 0  # Don't show empty slots for new bookings.
    readonly_fields = ('student', 'booking_reference', 'passenger_count', 'total_price', 'status', 'booked_at')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


# -----------------------------------------------------------------------------
# Custom Admin Classes for Main Models
# -----------------------------------------------------------------------------
from .models import User

admin.site.register(User)


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    """
    A comprehensive admin view for the Advertisement model. It includes
    inlines for related images and bookings, and provides powerful
    filtering and search capabilities.
    """
    list_display = ('title', 'advertiser', 'status', 'price', 'origin_city', 'destination_city', 'expires_at')
    list_filter = ('status', 'includes_accommodation', 'origin_city', 'destination_city')
    search_fields = ('title', 'description', 'advertiser__username', 'origin_city', 'destination_city')
    ordering = ('-created_at',)
    readonly_fields = ('view_count', 'created_at', 'updated_at', 'submitted_at', 'reviewed_at', 'reviewed_by')

    # Grouping fields into logical sections for a cleaner interface.
    fieldsets = (
        ('Core Information', {
            'fields': ('advertiser', 'title', 'description', 'status')
        }),
        ('Flight & Travel Details', {
            'fields': (
                'origin_city', 'destination_city', 'departure_date', 'return_date', 'flight_duration',
                'baggage_allowance')
        }),
        ('Pricing & Duration', {
            'fields': ('price', 'discount_percentage', 'includes_accommodation', 'holiday_duration')
        }),
        ('Moderation & Tracking', {
            'fields': ('rejection_feedback', 'reviewed_by', 'view_count', 'expires_at')
        }),
    )

    inlines = [AdvertisementImageInline, BookingInline]


admin.site.register(Booking)

# -----------------------------------------------------------------------------
# Communication Models Admin
# -----------------------------------------------------------------------------

class EnquiryReplyInline(admin.TabularInline):
    """
    Inline for showing replies within an enquiry. Made read-only as replies
    are part of the history.
    """
    model = EnquiryReply
    extra = 0
    readonly_fields = ('sender', 'message', 'created_at')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    """
    Admin view for managing student enquiries. Includes replies as an inline.
    """
    list_display = ('subject', 'student', 'advertisement', 'enquiry_type', 'is_read', 'is_replied', 'created_at')
    list_filter = ('enquiry_type', 'is_read', 'is_replied')
    search_fields = ('subject', 'message', 'student__username', 'advertisement__title')
    readonly_fields = ('student', 'advertisement', 'advertiser', 'subject', 'message', 'created_at')
    inlines = [EnquiryReplyInline]


# -----------------------------------------------------------------------------
# Analytics and Reporting Models Admin (Read-Only)
# -----------------------------------------------------------------------------

@admin.register(DailyStatistics)
class DailyStatisticsAdmin(admin.ModelAdmin):
    """
    A read-only view for daily site statistics. These are typically generated
    by an automated script, so direct editing is disabled.
    """
    list_display = ('date', 'total_users', 'new_students', 'new_advertisements', 'total_bookings', 'total_revenue')
    ordering = ('-date',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UniversityStatistics)
class UniversityStatisticsAdmin(admin.ModelAdmin):
    """
    A read-only view for university-specific statistics.
    """
    list_display = ('date', 'university_name', 'student_count', 'booking_count', 'total_spent')
    list_filter = ('university_name',)
    ordering = ('-date', 'university_name')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

# -----------------------------------------------------------------------------
# Registering other simple models
# -----------------------------------------------------------------------------

# Models like Favorite and AdvertisementView are best managed via inlines on
# their respective parent models (User and Advertisement), so we don't
# typically register them as top-level admin views to avoid clutter.
# However, if you need to view them directly, you can uncomment the lines below.

# @admin.register(Favorite)
# class FavoriteAdmin(admin.ModelAdmin):
#     list_display = ('student', 'advertisement', 'created_at')

# @admin.register(AdvertisementView)
# class AdvertisementViewAdmin(admin.ModelAdmin):
#     list_display = ('advertisement', 'viewer', 'ip_address', 'viewed_at')
#     list_filter = ('viewed_at',)
