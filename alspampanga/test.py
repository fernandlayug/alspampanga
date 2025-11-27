def ADD_ADMISSION(request):
    user = CustomUser.objects.get(id = request.user.id)
    municipality = Municipality.objects.all()
    student = Student.objects.get(admin_id = request.user.id)
    school_year = School_Year.objects.all()
    mode_delivery = ModeofDelivery.objects.all()
    region = Region.objects.all()
    
    #  Calculate the student's age
    today = datetime.date.today()
    birth_date = student.dob
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
   
    if request.method == "POST":
        civil_status = request.POST.get('civil_status')
        municipality_lc_id = request.POST.get('municipality_id')
        learning_center_id = request.POST.get('learning_center_id')
        community_type = request.POST.get('community_type')
        school_year_id = request.POST.get('school_year_id')
        admission_status = request.POST.get('admission_status')
        father_job = request.POST.get('father_job')
        mother_job = request.POST.get('mother_job')
        parent_cohabitation = request.POST.get('parent_cohabitation')
        reason_not_attending = request.POST.get('reason_not_attending')
        type_school = request.POST.get('type_school')
        transportation_type = request.POST.get('transportation_type')
        mode_id = request.POST.get('mode_id')
        
        #  Features used for prediction
        time_spent = float(request.POST.get('time_spent'))
        reason_cannot_cope = int(request.POST.get('reason_cannot_cope'))
        school_attended_public = int(request.POST.get('school_attended_public'))
        school_attended_private = int(request.POST.get('school_attended_private'))
        parent_cohabitation_living_together = int(request.POST.get('parent_cohabitation_living_together'))
        transportation_commute = int(request.POST.get('transportation_commute'))
        transportation_private_vehicle = int(request.POST.get('transportation_private_vehicle'))
        parent_cohabitation_widowed = int(request.POST.get('parent_cohabitation_widowed'))
        attend_class_regularly = int(request.POST.get('attend_class_regularly'))
        mother_job_other_services = int(request.POST.get('mother_job_other_services'))
        performance_scale = float(request.POST.get('performance_scale'))
        mother_job_housewife = int(request.POST.get('mother_job_housewife'))
        gender = int(request.POST.get('gender_feature'))
        internet_access = int(request.POST.get('internet_access'))
        guardian_mother = int(request.POST.get('guardian_mother'))
        reason_schools_far = int(request.POST.get('reason_schools_far'))
        travel_time = float(request.POST.get('travel_time'))
        financial_support = int(request.POST.get('financial_support'))
        days_available = float(request.POST.get('days_available'))
        distance_home_school = float(request.POST.get('distance_home_school'))
        last_grade_level = int(request.POST.get('last_grade_level'))
        job_status = int(request.POST.get('job_status'))
        father_job_status = int(request.POST.get('father_job_status'))
        community_rural = int(request.POST.get('community_rural'))
        father_education = int(request.POST.get('father_education'))
        mother_education = int(request.POST.get('mother_education'))
        child = int(request.POST.get('child'))
        reason_look_work = int(request.POST.get('reason_look_work'))
        family_education_support = int(request.POST.get('family_education_support'))
        community_urban = int(request.POST.get('community_urban'))
        
        if  Admission.objects.filter(sy_id_id=school_year_id, student_id_id=request.user.id).exists():
             messages.warning(request,'You are already registerd this School year')
             return redirect('add_admission')
         
         
        # Debug: Print the selected distance category
        print(f"Selected DistanceHomeSchool category: {distance_home_school}")
        
          
     
        admission = Admission (
            
            student_id_id = user.id,
            sy_id_id = school_year_id,
            civil_status = civil_status,
            municipality_id_id = municipality_lc_id,
            learning_center_id_id = learning_center_id,
            mode_id_id = mode_id,
            student_age=age,
            community_type = community_type,
            admission_status = admission_status,
            time_spent=time_spent,
            reason_cannot_cope=reason_cannot_cope,
            school_attended_public=school_attended_public,
            school_attended_private=school_attended_private,
            parent_cohabitation_living_together=parent_cohabitation_living_together,
            transportation_commute=transportation_commute,
            transportation_private_vehicle=transportation_private_vehicle,
            parent_cohabitation_widowed=parent_cohabitation_widowed,
            attend_class_regularly=attend_class_regularly,
            mother_job_other_services=mother_job_other_services,
            performance_scale=performance_scale,
            mother_job_housewife=mother_job_housewife,
            gender=gender,
            internet_access=internet_access,
            guardian_mother=guardian_mother,
            reason_schools_far=reason_schools_far,
            travel_time=travel_time,
            financial_support=financial_support,
            days_available=days_available,
            distance_home_school=distance_home_school,
            last_grade_level=last_grade_level,
            job_status=job_status,
            father_job_status=father_job_status,
            father_job=father_job,
            mother_job=mother_job,
            parent_cohabitation=parent_cohabitation,
            reason_not_attending=reason_not_attending,   
            child=child,
            family_education_support=family_education_support,
            father_education=father_education,
            mother_education=mother_education,
            community_rural=community_rural,
            community_urban=community_urban,
            reason_look_work=reason_look_work,
            type_school=type_school,
            transportation_type=transportation_type,
                
        )
        
        admission.save()
        messages.success(request, 'Admission successfully applied!')
        return redirect('add_admission')
   

    
    context = {
        'user':user,
        'municipality':municipality,
        'student':student,
        'school_year':school_year,
        'mode_delivery':mode_delivery,
        'region':region
 

    }
    
    return render(request, 'student/add_admission.html', context)