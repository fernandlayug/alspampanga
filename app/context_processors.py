from app.models import Admission

def transfer_notifications(request):
    if request.user.is_authenticated:
        user = request.user
        if user.user_type == '2':  # Assuming '2' is for faculty
            learning_centers = user.learning_center_set.all()
        else:
            learning_centers = []
            
        transfer_in_exists = Admission.objects.filter(
            learning_center_id__in=learning_centers,
            transfer="PENDING"
        ).count()
        
        transfer_out_exists = Admission.objects.filter(
            prev_learning_center_id__in=learning_centers,
            transfer="PENDING"
        ).count()
        
        return {
            'has_transferin': transfer_in_exists,
            'has_transferout': transfer_out_exists,
        }
    return {}