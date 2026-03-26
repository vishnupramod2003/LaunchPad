from django.urls import path, include
from . import views
from . import api_views # Import API views
from django.contrib.auth import views as auth_views
from .forms import StudentAuthenticationForm
from pages.views import manage_training
from pages.views import student_training_view
from pages.views import download_training_report
from pages.views import manage_announcements
from pages.views import upload_statistics

urlpatterns = [
    path('', views.landing_redirect_view, name='landing'),
    path('college-partner/', views.college_partner_view, name='college-partner'),
    path('college-request/', views.college_request_view, name='college-request'),
    path('company-request/', views.company_request_view, name='company-request'),
    path('company8/', views.company8_view, name='company8'),
    path('job-listings/', views.job_listings_view, name='job-listings'),
    path('lab-management/', views.lab_management_view, name='lab-management'),
    #path('login/', auth_views.LoginView.as_view(template_name='pages/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'), # Use your custom view from views.py
    path('manage-students/', views.manage_students_view, name='manage-students'),
    path('placement-applications/', views.placement_applications_view, name='placement-applications'),
    path('student-dashboard/', views.student_dashboard_view, name='student-dashboard'),
    
    # Student Management Pages
    path('manage-resumes/', views.manage_resumes_view, name='manage-resumes'),
    path('manage-documents/', views.manage_documents_view, name='manage-documents'),
    path('manage-certifications/', views.manage_certifications_view, name='manage-certifications'),
    path('manage-gradecards/', views.manage_gradecards_view, name='manage-gradecards'),
    
    path('tpc-admin/', views.tpc_admin_view, name='tpc-admin'),
    path('tpc-admin/placed-students/', views.tpc_placed_students_view, name='tpc-placed-students'),
    path('tpc-admin/placed-students/<int:drive_id>/', views.tpc_drive_placed_students_view, name='tpc-drive-placed-students'),
    
    # Statistics and Poster Generation
    path('tpc-admin/poster-generation/', views.poster_drives_list_view, name='poster_generation_drives'),
    path('tpc-admin/poster-generation/<int:drive_id>/', views.poster_generation_view, name='poster_generation'),
    path('statistics/', views.statistics_view, name='statistics'),
    
    # Custom login view with role-based redirection
    path('login/', views.custom_login_view, name='login'),

    
    # Recruitment Drive Approval
    path('approve-drive/<int:drive_id>/', views.approve_drive_view, name='approve-drive'),
    
    # Lab Management API endpoints
    path('api/labs/', views.get_all_labs_api, name='api-all-labs'),
    path('api/labs/add/', views.add_lab_api, name='api-add-lab'),
    path('api/labs/<int:lab_id>/remove/', views.remove_lab_api, name='api-remove-lab'),
    path('api/lab-schedule/', views.get_lab_schedule_api, name='api-lab-schedule'),
    path('api/book-slot/', views.book_lab_slot_api, name='api-book-slot'),
    path('api/unbook-slot/', views.unbook_lab_slot_api, name='api-unbook-slot'),
    path('api/booking-details/', views.get_booking_details_api, name='api-booking-details'),
    path('api/lab-timetable/upload/', views.upload_timetable_api, name='api-upload-timetable'),
    path('api/lab-timetable/', views.get_timetable_api, name='api-get-timetable'),
    path('api/lab-timetable/clear/', views.clear_timetable_api, name='api-clear-timetable'),
    path('api/lab-week-schedule/', views.get_week_schedule_api, name='api-week-schedule'),
    path('apply/<int:drive_id>/', views.apply_to_drive_view, name='apply_to_drive'),
    path('application/<int:app_id>/update/<str:status>/', views.update_application_status, name='update_application_status'),
    path('resume-builder/', views.resume_builder_view, name='resume-builder'),
    path('download-resume/<int:student_id>/', views.generate_resume_pdf, name='download-resume'),
    path('manage-training/', manage_training, name='manage-training'),
    path('student-training/', student_training_view, name='student-training'),
    path('manage-training/report/<int:session_id>/', download_training_report, name='download-training-report'),
    path('manage-announcements/', manage_announcements, name='manage-announcements'),
    path('admin-dashboard/statistics/upload/', upload_statistics, name='upload-statistics'),
    
    # --- Flutter App API V1 ---
    path('api/v1/login/', api_views.LoginAPIView.as_view(), name='api-login'),
    path('api/v1/dashboard/', api_views.StudentDashboardAPI.as_view(), name='api-dashboard'),
    path('api/v1/apply/<int:drive_id>/', api_views.ApplyDriveAPI.as_view(), name='api-apply'),
    path('api/v1/my-applications/', api_views.MyApplicationsAPI.as_view(), name='api-my-applications'),
    path('api/v1/resume/', api_views.ResumeAPI.as_view(), name='api-resume'),
    path('api/v1/training/', api_views.StudentTrainingAPI.as_view(), name='api-training'),
    path('api/v1/training/<int:session_id>/register/', api_views.RegisterTrainingAPI.as_view(), name='api-training-register'),
    path('api/v1/alumni-posts/', api_views.AlumniPostAPI.as_view(), name='api-alumni-posts'),
    path('api/v1/alumni-replies/<int:post_id>/', api_views.AlumniReplyAPI.as_view(), name='api-alumni-replies'),
    path('api/v1/notifications/', api_views.NotificationListAPI.as_view(), name='api-notifications'),
    path('api/v1/notifications/mark-read/', api_views.MarkNotificationReadAPI.as_view(), name='api-notifications-mark-read'),
    path('api/v1/profile-photo/', api_views.ProfilePhotoAPI.as_view(), name='api-profile-photo'),
    path('api/v1/request-otp/', api_views.RequestOTPAPI.as_view(), name='api-request-otp'),
    path('api/v1/change-password/', api_views.ChangePasswordAPI.as_view(), name='api-change-password'),
    path('api/v1/forgot-password/', api_views.ForgotPasswordAPI.as_view(), name='api-forgot-password'),
    path('student/drives/', views.student_drives_board, name='student-drives'),
    path('student/drives/<int:drive_id>/apply/', views.apply_for_drive, name='apply-drive'),
    path('student/drives/<int:drive_id>/feedback/', views.submit_drive_feedback, name='submit-feedback'),
    path('tpc-admin/drives/<int:drive_id>/feedback/pdf/', views.download_drive_feedback_pdf, name='download-feedback-pdf'),
    path('tpc-admin/upload-alumni/', views.upload_alumni_data, name='upload-alumni'),
    path('alumni-connect/', views.alumni_connect_view, name='alumni-connect'),
    path('alumni-connect/post/', views.create_alumni_post, name='create-alumni-post'),
    path('alumni-connect/reply/<int:post_id>/', views.create_alumni_reply, name='create-alumni-reply'),
    path('company/offer/single/', views.send_single_offer, name='send_single_offer'),
    path('company/offer/bulk/', views.send_bulk_offers, name='send_bulk_offers'),
    path('student/offer/<int:offer_id>/<str:action>/', views.student_offer_action, name='student_offer_action'),
    path('api/chat/messages/<int:user_id>/', views.get_chat_messages, name='get_chat_messages'),
    path('api/chat/send/', views.send_chat_message, name='send_chat_message'),
    path('tpc-admin/communications/', views.tpc_communications_view, name='tpc_communications'),
    
    path('mark-notifications-read/', views.mark_notifications_read, name='mark_notifications_read'),
    path('launchpad-admin/', views.launchpad_admin_view, name='launchpad-admin'),
    path('launchpad-admin/college/<int:req_id>/<str:action>/', views.process_college_request, name='process-college-request'),
    path('launchpad-admin/company/<int:req_id>/<str:action>/', views.process_company_request, name='process-company-request'),
    path('student/profile/', views.student_profile_view, name='student-profile'),
    path('api/request-otp/', views.request_otp_view, name='request_otp'),
    path('api/change-password/', views.verify_otp_and_change_password, name='change_password'),
    path('tpc-admin/student/<int:student_id>/', views.tpc_student_profile_view, name='tpc-student-profile'),
    path('tpc-admin/training/<int:session_id>/report/', views.download_training_report, name='download-training-report'),

    # Forgot / Reset Password
    path('forgot-password/', views.forgot_password_view, name='forgot-password'),
    path('reset-password/<str:token>/', views.reset_password_view, name='reset-password'),

]
