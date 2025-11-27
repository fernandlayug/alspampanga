from django.shortcuts import render,redirect
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from app.models import CustomUser, Municipality, Barangay, Student, School_Year, Admission, ModeofDelivery, Region
from django.contrib import messages
import numpy as np 
import os
import joblib
from django.utils.safestring import mark_safe
from sklearn.preprocessing import StandardScaler
from django.core.mail import EmailMessage, send_mail
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth import authenticate, login, logout
from . token import generate_token
from django.utils import timezone      # ✅ add this
import datetime
from xgboost import XGBClassifier   # add this at the top

@login_required(login_url='/')
def HOME(request):
    return render(request, 'student/home.html')

# def REGISTRATION(request):
#     return render(request,'registration.html')
def TERMSCONDITION(request):
    return render(request,'student/termscondition.html')

def REGISTRATION(request):
   
    if request.method == "POST":
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
                      
        if  CustomUser.objects.filter(email=email).exists():
             messages.warning(request,'Email is aleady taken')
             return redirect('registration')
        if  CustomUser.objects.filter(username=username).exists():
             messages.warning(request,'Username is aleady taken')
             return redirect('registration')     
        else:
            user = CustomUser(
                first_name = first_name,
                last_name = last_name,
                username = username,
                email = email,
                user_type = 3,
                )        
            user.set_password(password)
            
            user.is_active =  False
            user.save()
            
                    # Welcome Email
            subject = "Welcome to ALS Pampanga Login!!"
            message = "Hello " + user.first_name + "!! \n" + "Welcome to ALS Pampanga!! \nThank you for registering to our website\n. We have also sent you a confirmation email, please confirm your email address. \n\nThank You\nALS Pampanga"        
            from_email = settings.EMAIL_HOST_USER
            to_list = [user.email]
            send_mail(subject, message, from_email, to_list, fail_silently=False)
            
            # Email Address Confirmation Email
            current_site = get_current_site(request)
            email_subject = "Confirm your Email @ ALS Pampanga - Login!!"
            message2 = render_to_string('email_confirmation.html',{
                
                'name': user.first_name,
                'domain': current_site.domain,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': generate_token.make_token(user)
            })
            email = EmailMessage(
            email_subject,
            message2,
            settings.EMAIL_HOST_USER,
            [user.email],
            )
            send_mail(email_subject, message2, from_email, to_list, fail_silently=False)
        
          
            login_link = reverse('login')  # Assuming 'login' is the name of your login URL pattern
            homepage_link = reverse('homepage')  # Assuming 'login' is the name of your login URL pattern
            #login_message = f'{user.first_name} {user.last_name} is successfully registered. <a href="{login_link}">Click here to login.</a>'
            login_message = f'{user.first_name} {user.last_name} is successfully registered. To complete your registration and activate your account, please verify your email address. We’ve sent a verification email to {user.email}. <a href="{homepage_link}">Click here to go back to Homepage.</a>'
            messages.success(request, mark_safe(login_message))
            return redirect('registration')
    
    
    return render(request, 'registration.html')



def REGISTRATION_BYPASS(request):
   
    if request.method == "POST":
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
                      
        if email and CustomUser.objects.filter(email=email).exists():
             messages.warning(request,'Email is aleady taken')
             return redirect('registration')
        if  CustomUser.objects.filter(username=username).exists():
             messages.warning(request,'Username is aleady taken')
             return redirect('registration')     
        else:
            user = CustomUser(
                first_name = first_name,
                last_name = last_name,
                username = username,
                email = email if email else None,
                user_type = 3,
                )        
            user.set_password(password)
            user.save()
            
            
            
          
            login_link = reverse('login')  # Assuming 'login' is the name of your login URL pattern
            login_message = f'{user.first_name} {user.last_name} is successfully added. <a href="{login_link}">Click here to login.</a>'
            messages.success(request, mark_safe(login_message))
            return redirect('registration_bypass')
    
    return render(request, 'registration_bypass.html')



def activate(request,uidb64,token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        myuser = CustomUser.objects.get(pk=uid)
    except (TypeError,ValueError,OverflowError,CustomUser.DoesNotExist):
        myuser = None

    if myuser is not None and generate_token.check_token(myuser,token):
        myuser.is_active = True
        # user.profile.signup_confirmation = True
        myuser.save()
        login(request,myuser)
        messages.success(request, "Your Account has been activated!!")
        return redirect('login')
    else:
        return render(request,'activation_failed.html')

@login_required(login_url='/')  
def BASIC_INFORMATION(request):
    user = CustomUser.objects.get(id = request.user.id)
    region = Region.objects.all()
    
    # student = Student.objects.get(admin_id = request.user.id)
    
    try:
        student = Student.objects.get(admin_id=request.user.id)
        selected_municipality_id = student.municipality_id_id
        selected_barangay_id = student.barangay_id_id
    except Student.DoesNotExist:
        student = None
        selected_municipality_id = None
        selected_barangay_id = None
        # messages.warning(request, 'Student profile does not exist for this user.')
    
    print (user)
    context = {
        'user':user,
        'region':region,
        'student':student,
        'selected_barangay_id':selected_barangay_id,
        'selected_municipality_id':selected_municipality_id
    }
    return render(request,'student/basic_information.html', context)

@login_required(login_url='/')  
def UPDATE_INFORMATION(request):
   
      if request.method == "POST":
        student_id = request.POST.get('student_id')
        profile_pic = request.FILES.get("profile_pic")
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        mobile = request.POST.get('mobile')
        gender = request.POST.get('gender')
        dob = request.POST.get('dob')
   
        
        user = CustomUser.objects.get(id=student_id)
       

        if profile_pic !=None and profile_pic != "":
            user.profile_pic = profile_pic
            
        user.first_name = first_name
        user.last_name = last_name
               
        user.save()
        
       
        try:
            student = Student.objects.get(admin_id = student_id)
            student.region_id_id = region_id
            student.province_id_id = province_id
            student.municipality_id_id = municipality_id
            student.barangay_id_id = barangay_id
            student.mobile_no = mobile
            student.gender = gender
            student.dob = dob
            
        except Student.DoesNotExist:
            student = Student (
            admin_id = student_id,
            region_id_id=region_id,
            province_id_id=province_id,
            municipality_id_id=municipality_id,
            barangay_id_id=barangay_id,
            mobile_no=mobile,
            gender=gender,
            dob = dob
            # Add other required fields for student creation
        )
       
        student.save()
        
        student = Student.objects.get(admin_id = request.user.id)
        municipality = Municipality.objects.all()
        context = {
            "student":student,
            "municipality":municipality
            
        }
        messages.success(request,'Record are successfully updated')
        # return redirect('update_information')
        update_success = True
        
        return render(request,'student/basic_information.html', context)

@login_required(login_url='/')  
# def ADD_ADMISSION(request):
#     user = CustomUser.objects.get(id = request.user.id)
#     municipality = Municipality.objects.all()
#     student = Student.objects.get(admin_id = request.user.id)
#     school_year = School_Year.objects.all()
#     mode_delivery = ModeofDelivery.objects.all()
#     region = Region.objects.all()
    
#      # Calculate the student's age
#     today = datetime.date.today()
#     birth_date = student.dob
#     age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
   
#     if request.method == "POST":
#         civil_status = request.POST.get('civil_status')
#         municipality_lc_id = request.POST.get('municipality_id')
#         learning_center_id = request.POST.get('learning_center_id')
#         community_type = request.POST.get('community_type')
#         school_year_id = request.POST.get('school_year_id')
#         admission_status = request.POST.get('admission_status')
#         father_job = request.POST.get('father_job')
#         mother_job = request.POST.get('mother_job')
#         parent_cohabitation = request.POST.get('parent_cohabitation')
#         reason_not_attending = request.POST.get('reason_not_attending')
#         type_school = request.POST.get('type_school')
#         transportation_type = request.POST.get('transportation_type')
#         mode_id = request.POST.get('mode_id')
        
#          # Features used for prediction
#         time_spent = float(request.POST.get('time_spent'))
#         reason_cannot_cope = int(request.POST.get('reason_cannot_cope'))
#         school_attended_public = int(request.POST.get('school_attended_public'))
#         school_attended_private = int(request.POST.get('school_attended_private'))
#         parent_cohabitation_living_together = int(request.POST.get('parent_cohabitation_living_together'))
#         transportation_commute = int(request.POST.get('transportation_commute'))
#         transportation_private_vehicle = int(request.POST.get('transportation_private_vehicle'))
#         parent_cohabitation_widowed = int(request.POST.get('parent_cohabitation_widowed'))
#         attend_class_regularly = int(request.POST.get('attend_class_regularly'))
#         mother_job_other_services = int(request.POST.get('mother_job_other_services'))
#         performance_scale = float(request.POST.get('performance_scale'))
#         mother_job_housewife = int(request.POST.get('mother_job_housewife'))
#         gender = int(request.POST.get('gender_feature'))
#         internet_access = int(request.POST.get('internet_access'))
#         guardian_mother = int(request.POST.get('guardian_mother'))
#         reason_schools_far = int(request.POST.get('reason_schools_far'))
#         travel_time = float(request.POST.get('travel_time'))
#         financial_support = int(request.POST.get('financial_support'))
#         days_available = float(request.POST.get('days_available'))
#         distance_home_school = float(request.POST.get('distance_home_school'))
#         last_grade_level = int(request.POST.get('last_grade_level'))
#         job_status = int(request.POST.get('job_status'))
#         father_job_status = int(request.POST.get('father_job_status'))
#         community_rural = int(request.POST.get('community_rural'))
#         father_education = int(request.POST.get('father_education'))
#         mother_education = int(request.POST.get('mother_education'))
#         child = int(request.POST.get('child'))
#         reason_look_work = int(request.POST.get('reason_look_work'))
#         family_education_support = int(request.POST.get('family_education_support'))
#         community_urban = int(request.POST.get('community_urban'))
        
#         if  Admission.objects.filter(sy_id_id=school_year_id, student_id_id=request.user.id).exists():
#              messages.warning(request,'You are already registerd this School year')
#              return redirect('add_admission')
         
         
#         # Debug: Print the selected distance category
#         print(f"Selected DistanceHomeSchool category: {distance_home_school}")
        
          
#         # Load the model
#         model_path = os.path.join(settings.BASE_DIR, 'app/best_xgb_model_17.pkl')
#         model = joblib.load(model_path)
            
#         # Prepare data for prediction
#         numerical_data = np.array([[parent_cohabitation_widowed,school_attended_private,reason_cannot_cope,financial_support,
#                                     attend_class_regularly,reason_schools_far,parent_cohabitation_living_together,internet_access,
#                                     mother_job_other_services,father_job_status,gender,guardian_mother,school_attended_public]])
           
#         # Debug: Print input data
#         print(f"Numerical Input data: {numerical_data}")
        
#         # Load scaler (ensure this scaler is the one used during training)
#         scaler_path = os.path.join(settings.BASE_DIR, 'app/scaler_7.pkl')
#         scaler = joblib.load(scaler_path)
        
#          # Debug: Print scaler parameters
#         print(f"Scaler mean: {scaler.mean_}")
#         print(f"Scaler scale: {scaler.scale_}")
        
#         # Scale the data
#         numerical_data_scaled = scaler.transform(numerical_data)
        
#         # Debug: Print scaled data
#         print(f"Scaled numerical data: {numerical_data_scaled}")
        
        
#         # Load the encoder for ordinal values
#         encoder_path = os.path.join(settings.BASE_DIR, 'app/encoder_7.pkl')
#         encoder = joblib.load(encoder_path)

#         # Prepare ordinal data for encoding
#         ordinal_data = [[performance_scale, travel_time, days_available, distance_home_school]]
        
#         # Debug: Print ordinal input data
#         print(f"Ordinal input data: {ordinal_data}")
        
#         # Encode the ordinal data
#         ordinal_data_encoded = encoder.transform(ordinal_data)
        
#         # Debug: Print encoded ordinal data
#         print(f"Encoded ordinal data: {ordinal_data_encoded}")
        
#         # Combine scaled numerical and encoded ordinal data
#         data_processed = np.hstack((numerical_data_scaled, ordinal_data_encoded))
#          #Make prediction
        
#         # Debug: Print combined processed data
#         print(f"Combined processed data: {data_processed}")
        
#         probabilities = model.predict_proba(data_processed)[0]
        
#         # Debug: Print raw probabilities to verify model output
#         print(f"Raw probabilities: {probabilities}")
        
#         # Interpret prediction as percentage
#         retention_probability = round(probabilities[1] * 100, 2)
#         dropout_probability = round(probabilities[0] * 100, 2)
        
        
#         # Debug: Print interpreted probabilities to verify correct interpretation
#         print(f"Retention Probability: {retention_probability}%")
#         print(f"Dropout Probability: {dropout_probability}%")
        
#         admission = Admission (
            
#             student_id_id = user.id,
#             sy_id_id = school_year_id,
#             civil_status = civil_status,
#             municipality_id_id = municipality_lc_id,
#             learning_center_id_id = learning_center_id,
#             mode_id_id = mode_id,
#             student_age=age,
#             community_type = community_type,
#             admission_status = admission_status,
#             time_spent=time_spent,
#             reason_cannot_cope=reason_cannot_cope,
#             school_attended_public=school_attended_public,
#             school_attended_private=school_attended_private,
#             parent_cohabitation_living_together=parent_cohabitation_living_together,
#             transportation_commute=transportation_commute,
#             transportation_private_vehicle=transportation_private_vehicle,
#             parent_cohabitation_widowed=parent_cohabitation_widowed,
#             attend_class_regularly=attend_class_regularly,
#             mother_job_other_services=mother_job_other_services,
#             performance_scale=performance_scale,
#             mother_job_housewife=mother_job_housewife,
#             gender=gender,
#             internet_access=internet_access,
#             guardian_mother=guardian_mother,
#             reason_schools_far=reason_schools_far,
#             travel_time=travel_time,
#             financial_support=financial_support,
#             days_available=days_available,
#             distance_home_school=distance_home_school,
#             last_grade_level=last_grade_level,
#             job_status=job_status,
#             father_job_status=father_job_status,
#             father_job=father_job,
#             mother_job=mother_job,
#             parent_cohabitation=parent_cohabitation,
#             reason_not_attending=reason_not_attending,   
#             child=child,
#             family_education_support=family_education_support,
#             father_education=father_education,
#             mother_education=mother_education,
#             community_rural=community_rural,
#             community_urban=community_urban,
#             reason_look_work=reason_look_work,
#             type_school=type_school,
#             transportation_type=transportation_type,
#             retention_rate=retention_probability,
#             dropout_rate=dropout_probability            
#         )
        
#         admission.save()
#         messages.success(request, 'Admission successfully applied!')
#         return redirect('add_admission')
   

    
#     context = {
#         'user':user,
#         'municipality':municipality,
#         'student':student,
#         'school_year':school_year,
#         'mode_delivery':mode_delivery,
#         'region':region
 

#     }
    
#     return render(request, 'student/add_admission.html', context)
#----------------------------------- this is plain saves only -------------
def ADD_ADMISSION(request):
    user = CustomUser.objects.get(id = request.user.id)
    municipality = Municipality.objects.all()
    student = Student.objects.get(admin_id = request.user.id)
    school_year = School_Year.objects.all()
    mode_delivery = ModeofDelivery.objects.all()
    region = Region.objects.all()
    
     # Calculate the student's age
    today = datetime.date.today()
    birth_date = student.dob
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
   
    if request.method == "POST":

        municipality_lc_id = request.POST.get('municipality_id')
     
        school_year_id = request.POST.get('school_year_id')
        admission_status = request.POST.get('admission_status')
        mode_id = request.POST.get('mode_id')
        faculty_id = request.POST.get('faculty_id')
               
        if  Admission.objects.filter(sy_id_id=school_year_id, student_id_id=request.user.id).exists():
             messages.warning(request,'You are already registerd this School year')
             return redirect('add_admission')
         
         
        # Debug: Print the selected distance category
        # print(f"Selected DistanceHomeSchool category: {distance_home_school}")
        
          
     
        admission = Admission (
            
            student_id_id = user.id,
            sy_id_id = school_year_id,
            # civil_status = civil_status,
            municipality_id_id = municipality_lc_id,

            mode_id_id = mode_id,
            student_age=age,
            # community_type = community_type,
            admission_status = admission_status,
            
            faculty_id_id = faculty_id,
            potential_status=1,                # ✅ Set True (1)
            potential_date=timezone.now().date(),

                          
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
#-----------------------------------------


def VIEW_ADMISSION(request):
    admission = Admission.objects.filter(student_id_id=request.user.id)
    students = Student.objects.all()
     
    context = {
        'admission':admission,
        'student':students,
           
    }

    return render(request, 'student/view_admission.html', context)