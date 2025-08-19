# urls.py

from django.contrib.auth import views as auth_views
from django.urls import path, include

from . import views

urlpatterns = [
    # Authentication URLs
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='auth/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('auth/callback/', views.social_auth_callback, name='social_auth_callback'),

    # Public/Student URLs
    path('', views.AdvertisementListView.as_view(), name='home'),
    path('advertiser/', include([
        path('dashboard/', views.AdvertiserDashboardView.as_view(), name='advertiser_dashboard'),
        path('advertisements/<int:pk>/', views.advertisement_detail, name='advertisement_detail'),
        path('advertisements/', views.AdvertisementListView.as_view(), name='advertisement_list'),  # Add this
        path('advertisements/create/', views.AdvertisementCreateView.as_view(), name='ad_create'),
        path('advertisements/<int:pk>/edit/', views.AdvertisementUpdateView.as_view(), name='ad_edit'),
        path('advertisements/<int:pk>/submit/', views.submit_for_review, name='submit_for_review'),
        path('enquiries/', views.AdvertiserEnquiryListView.as_view(), name='advertiser_enquiries'),
        path('enquiries/<int:pk>/reply/', views.reply_to_enquiry, name='reply_enquiry'),
    ])),

    # Student Dashboard
    path('student/bookings/', views.StudentBookingListView.as_view(), name='student_bookings'),
    path('student/<int:pk>/', views.booking_detail, name='booking_detail'),
    path('favourite_ads/', views.favourite_ads, name='favourite_ads'),
    path('create_booking/<int:pk>/', views.create_booking, name='create_booking'),
    path('create_enquiry/<int:id>/', views.create_enquiry, name='create_enquiry'),

    # Advertiser URLs
    path('advertiser/', include([
        path('dashboard/', views.AdvertiserDashboardView.as_view(), name='advertiser_dashboard'),
        path('advertisements/create/', views.AdvertisementCreateView.as_view(), name='ad_create'),
        path('advertisements/<int:pk>/edit/', views.AdvertisementUpdateView.as_view(), name='ad_edit'),
        path('advertisements/<int:pk>/submit/', views.submit_for_review, name='submit_for_review'),
        path('enquiries/', views.AdvertiserEnquiryListView.as_view(), name='advertiser_enquiries'),
        path('enquiries/<int:pk>/reply/', views.reply_to_enquiry, name='reply_enquiry'),
        path('my_ads/', views.MyAdvertisementsView.as_view(), name='my_advertisements'),
    ])),

    # Moderator URLs
    path('moderator/', include([
        path('pending/', views.PendingAdvertisementsView.as_view(), name='pending_advertisements'),
        path('review/<int:pk>/', views.review_advertisement, name='review_advertisement'),
        path('quick-review/<int:pk>/', views.quick_review_action, name='quick_review'),  # Add this
    ])),

    # Management URLs
    path('management/', include([
        path('dashboard/', views.ManagementDashboardView.as_view(), name='management_dashboard'),
        path('export/<str:report_type>/', views.export_report, name='export_report'),
    ])),
]

# API URLs (for AJAX requests)
api_urlpatterns = [
    path('api/advertisements/<int:pk>/favorite/', views.toggle_favorite, name='api_toggle_favorite'),
]

# Add API patterns to main urlpatterns
urlpatterns += api_urlpatterns
