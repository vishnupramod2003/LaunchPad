from .models import Notification

def notifications(request):
    """
    Context processor to provide notifications to templates.
    Checks if user is authenticated and is a TPC admin or student.
    """
    if request.user.is_authenticated and request.user.role in ['TPC_ADMIN', 'STUDENT']:
        user_notifications = request.user.notifications.all()
        unread_count = user_notifications.filter(is_read=False).count()
        # Get top 5 recent notifications for the dropdown
        recent_notifications = user_notifications[:5]
        return {
            'notifications': recent_notifications,
            'unread_notifications_count': unread_count,
        }
    return {
        'notifications': [],
        'unread_notifications_count': 0,
    }
