from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from app.models import CustomUser, ModeofDelivery, Region, Province, Barangay, District, Teacher, School_Year, Student, Admission, Learning_Center, Program, ProgramCategory, ProgramType, Municipality,Intervention, Livelihood, LivelihoodCategory, Sector
from django.http import HttpResponseBadRequest
from django.contrib import messages
from django.urls import reverse
import xlsxwriter # type: ignore
from django.http import HttpResponse

from django.contrib.staticfiles import finders
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from io import BytesIO
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from django.templatetags.static import static
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.template.loader import render_to_string
from datetime import date, datetime
from django.utils.safestring import mark_safe
from django.db.models.functions import TruncMonth, ExtractYear
from django.shortcuts import render, redirect, get_object_or_404
from datetime import date, datetime
import openpyxl

@login_required(login_url='/')

def HOME(request):
    user = request.user  # logged-in teacher

    # ----------------- Admissions Filter -----------------
    school_years = School_Year.objects.all().order_by("-sy_start")
    selected_school_year_id = request.GET.get("school_year")

    admissions = Admission.objects.none()  # fallback if something fails

    try:
        if selected_school_year_id and selected_school_year_id != "all":
            selected_school_year = School_Year.objects.get(id=selected_school_year_id)
            admissions = Admission.objects.filter(
                Q(learning_center_id__faculty_id=user) | Q(faculty_id=user),
                sy_id=selected_school_year
            ).distinct()
        else:
            admissions = Admission.objects.filter(
                Q(learning_center_id__faculty_id=user) | Q(faculty_id=user)
            ).distinct()
            selected_school_year = None
    except School_Year.DoesNotExist:
        selected_school_year = None

    # Student counts
    student_counts = admissions.aggregate(
        total=Count('id'),
        potential=Count('id', filter=Q(admission_status="Potential")),
        registered=Count('id', filter=Q(admission_status="Registered")),
        enrolled_in_lis=Count('id', filter=Q(admission_status="Enrolled in LIS")),
        completer=Count('id', filter=Q(admission_status="Completer")),
        noncompleter=Count('id', filter=Q(admission_status="Non-Completer")),
        aeregistrants=Count('id', filter=Q(admission_status="AE Registrants")),
        aetakers=Count('id', filter=Q(admission_status="AE Takers")),
        passer=Count('id', filter=Q(admission_status="Passer")),
        nonpasser=Count('id', filter=Q(admission_status="Non-Passer")),
    )

    students_per_center = (
        admissions.values("learning_center_id__lc_name")
        .annotate(
            total_students=Count("id"),
            male_students=Count("id", filter=Q(student_id__student__gender="Male")),
            female_students=Count("id", filter=Q(student_id__student__gender="Female")),
        )
        .order_by("learning_center_id__lc_name")
    )

    # Fetch school years
    school_year = School_Year.objects.all()

    # ----------------- Livelihood Filter  -----------------
    selected_livelihood_year = request.GET.get("livelihood_year")

    livelihood_years = (
        Livelihood.objects.filter(faculty_id=user)
        .annotate(year=ExtractYear("program_start"))
        .values_list("year", flat=True)
        .distinct()
        .order_by("-year")
    )

    # ----------------- ALS-EST (Education and Skills) program -----------------
    try:
        als_est_category = LivelihoodCategory.objects.get(
            livelihoodcategory_name="ALS-EST (Education and Skills) Program"
        )
        als_est_programs = Livelihood.objects.filter(
            faculty_id=user,
            livelihoodcategory_id=als_est_category
        )
        # Apply year filter if selected
        if selected_livelihood_year:
            als_est_programs = als_est_programs.filter(
                program_start__year=selected_livelihood_year
            )

        als_est_participants = (
            als_est_programs
            .values("livelihoodprogram_id__program_name")
            .annotate(
                total_male=Sum("participant_male"),
                total_female=Sum("participant_female"),
                total_participants=Sum("participant_male") + Sum("participant_female"),
            )
            .order_by("livelihoodprogram_id__program_name")
        )
    except LivelihoodCategory.DoesNotExist:
        als_est_participants = []

    # ----------------- ALS Literacy Cum Livelihood Program -----------------
    try:
        als_lcl_category = LivelihoodCategory.objects.get(
            livelihoodcategory_name="ALS Literacy Cum Livelihood Program"
        )
        als_lcl_programs = Livelihood.objects.filter(
            faculty_id=user,
            livelihoodcategory_id=als_lcl_category
        )
        # Apply year filter if selected
        if selected_livelihood_year:
            als_lcl_programs = als_lcl_programs.filter(
                program_start__year=selected_livelihood_year
            )

        als_lcl_participants = (
            als_lcl_programs
            .values("livelihoodprogram_id__program_name")
            .annotate(
                total_male=Sum("participant_male"),
                total_female=Sum("participant_female"),
                total_participants=Sum("participant_male") + Sum("participant_female"),
            )
            .order_by("livelihoodprogram_id__program_name")
        )
    except LivelihoodCategory.DoesNotExist:
        als_lcl_participants = []

    context = {
        'school_year': school_year,
        'school_years': school_years,
        'selected_school_year': selected_school_year.id if selected_school_year else None,
        'selected_school_year_id': selected_school_year_id,

        'student_count': student_counts['total'],
        'student_count_potential': student_counts['potential'],
        'student_count_registered': student_counts['registered'],
        'student_count_enrolled_in_lis': student_counts['enrolled_in_lis'],
        'student_count_completer': student_counts['completer'],
        'student_count_noncompleter': student_counts['noncompleter'],
        'student_count_aeregistrants': student_counts['aeregistrants'],
        'student_count_aetakers': student_counts['aetakers'],
        'student_count_passer': student_counts['passer'],
        'student_count_nonpasser': student_counts['nonpasser'],

        'students_per_center': list(students_per_center),

        'livelihood_years': livelihood_years,
        'selected_livelihood_year': int(selected_livelihood_year) if selected_livelihood_year else None,
        'als_est_participants': list(als_est_participants),
        'als_lcl_participants': list(als_lcl_participants),
        'admissions': admissions,
    }

    return render(request, 'teacher/home.html', context)

@login_required(login_url='/')
# def VIEW_STUDENTADMISSION(request):
#     if request.method == "GET":
#         sy_id = request.GET.get('sy_id')
#         learning_center_id = request.GET.get('learning_center')
#         programtype_id = request.GET.get('programtype')  
#         status = request.GET.get('status')  # Add status filter

#         if not sy_id:
#             # Handle the case where sy_id is missing
#             return HttpResponseBadRequest("Missing 'sy_id' parameter")

#         try:
#             # Convert sy_id to an integer if necessary
#             sy_id = int(sy_id)
#         except ValueError:
#             # Handle the case where sy_id is not a valid integer
#             return HttpResponseBadRequest("'sy_id' must be an integer")
        
#           # Get the logged-in user
#         user = request.user
        
#         # Retrieve the learning centers associated with the logged-in faculty
#         if user.user_type == '2':  # Assuming '2' is for faculty
#             learning_centers = Learning_Center.objects.filter(faculty_id=user)
#         else:
#             learning_centers = Learning_Center.objects.none()

#         # Filter admissions by school year and learning center
#         admission = Admission.objects.filter(sy_id_id=sy_id, learning_center_id__in=learning_centers)

#         if learning_center_id:
#             try:
#                 learning_center_id = int(learning_center_id)
#                 admission = admission.filter(learning_center_id=learning_center_id)
#             except ValueError:
#                 # Handle the case where learning_center_id is not a valid integer
#                 return HttpResponseBadRequest("'learning_center' must be an integer")
        
#         if programtype_id:
#             try:
#                 programtype_id = int(programtype_id)
#                 admission = admission.filter(programtype_id=programtype_id)
#             except ValueError:
#                 return HttpResponseBadRequest("'program' must be an integer")
            
#         if status:
#             admission = admission.filter(admission_status=status)  

#          # ----------------- SUMMARY -----------------
#         total_students = admission.count()
#         total_male = admission.filter(student_id__student__gender='Male').count()
#         total_female = admission.filter(student_id__student__gender='Female').count()

#         # Status summary
#         statuses = ["Potential","Registered", "Enrolled in LIS", "Completer","Non-Completer","AE Registrants","AE Takers","Passer","Non-Passer"]
#         status_summary = {}
#         for s in statuses:
#             status_summary[s] = admission.filter(admission_status=s).count()

#         # ----------------- CONTEXT -----------------
#         school_year = School_Year.objects.all()
        
#         programtypes = ProgramType.objects.all()  # Retrieve all programs
        
#         statuses = ["Potential","Registered", "Enrolled in LIS", "Completer","Non-Completer","AE Registrants","AE Takers","Passer","Non-Passer"]  # Define statuses


#         context = {
#             'school_year': school_year,
#             'admission': admission,
#             'sy_id':sy_id,
#             'learning_centers': learning_centers,
#             'programtypes': programtypes,
#             'statuses': statuses,
#             'selected_learning_center': learning_center_id ,
#             'selected_programtype': programtype_id,  # Pass the selected program ID
#             'selected_status': status,  

#             'total_students': total_students,
#             'total_male': total_male,
#             'total_female': total_female,
#             'status_summary': status_summary,
#         }

#         return render(request, 'teacher/view_mystudent.html', context)
#     else:
#         return HttpResponseBadRequest("Invalid request method")

def VIEW_STUDENTADMISSION(request):
    if request.method != "GET":
        return HttpResponseBadRequest("Invalid request method")

    sy_id = request.GET.get('sy_id')
    learning_center_id = request.GET.get('learning_center')
    programtype_id = request.GET.get('programtype')
    status = request.GET.get('status')

    if not sy_id:
        return HttpResponseBadRequest("Missing 'sy_id' parameter")

    try:
        sy_id = int(sy_id)
    except ValueError:
        return HttpResponseBadRequest("'sy_id' must be an integer")

    user = request.user

    # --- Faculty-only logic ---
    # Show students under this faculty (via faculty_id)
    # Include those without learning_center or program assignments
    admission = Admission.objects.filter(
        sy_id_id=sy_id,
        faculty_id=user
    )

    # Limit dropdown of learning centers to those handled by this faculty
    learning_centers = Learning_Center.objects.filter(faculty_id=user)

    # --- Optional Filters ---
    if learning_center_id:
        try:
            learning_center_id = int(learning_center_id)
            admission = admission.filter(learning_center_id=learning_center_id)
        except ValueError:
            return HttpResponseBadRequest("'learning_center' must be an integer")

    if programtype_id:
        try:
            programtype_id = int(programtype_id)
            admission = admission.filter(programtype_id=programtype_id)
        except ValueError:
            return HttpResponseBadRequest("'programtype' must be an integer")

    if status:
        admission = admission.filter(admission_status=status)

    # --- Summary Counts ---
    total_students = admission.count()
    total_male = admission.filter(student_id__student__gender='Male').count()
    total_female = admission.filter(student_id__student__gender='Female').count()

    statuses = [
        "Potential", "Registered", "Enrolled in LIS", "Completer",
        "Non-Completer", "AE Registrants", "AE Takers", "Passer", "Non-Passer"
    ]
    status_summary = {s: admission.filter(admission_status=s).count() for s in statuses}

    # --- Context ---
    context = {
        'school_year': School_Year.objects.all(),
        'admission': admission,
        'sy_id': sy_id,
        'learning_centers': learning_centers,
        'programtypes': ProgramType.objects.all(),
        'statuses': statuses,

        'selected_learning_center': learning_center_id,
        'selected_programtype': programtype_id,
        'selected_status': status,

        'total_students': total_students,
        'total_male': total_male,
        'total_female': total_female,
        'status_summary': status_summary,
    }

    return render(request, 'teacher/view_mystudent.html', context)

def EDIT_STUDENTADMISSION(request, id):
    admission = Admission.objects.get(id=id)  
    program = Program.objects.all()
    programcategory = ProgramCategory.objects.filter(program_id__name='Accreditation and Equivalency Programs')
    programtype = ProgramType.objects.filter(programcategory_id__programcategory_name='Accreditation and Equivalency (A&E) Program')
    student = Student.objects.all()
    municipality = Municipality.objects.all()
    sy_id = request.GET.get('sy_id')

    learningcenter = Learning_Center.objects.filter(faculty_id=request.user, status='Active')
    
    context = {
        'admission': admission,  # now a single object
        'program': program,
        'programcategory': programcategory,
        'programtype': programtype,
        'student': student,
        'municipality': municipality,
        'sy_id': sy_id,
        'learningcenter': learningcenter,
    }
    return render(request, 'teacher/edit_admission.html', context)


# def EDIT_STUDENTINFORMATION(request, id):

#     admission = Admission.objects.filter(id = id)
#     program = Program.objects.all()
#     programcategory = ProgramCategory.objects.filter(program_id__name = 'Accreditation and Equivalency Programs')
#     programtype = ProgramType.objects.filter(programcategory_id__programcategory_name = 'Accreditation and Equivalency (A&E) Program')
#     student = Student.objects.all()
#     region = Region.objects.all()
#     municipality = Municipality.objects.all()
#     sy_id = request.GET.get('sy_id') 

#     selected_municipality_id = student.municipality_id_id
#     selected_barangay_id = student.barangay_id_id

#     context = {
#        'admission':admission,
#        'program':program,
#        'programcategory':programcategory,
#        'programtype':programtype,
#        'student':student,
#        'municipality':municipality,
#        'region':region,
#        'sy_id': sy_id,
#         'selected_municipality_id': selected_municipality_id,
#         'selected_barangay_id': selected_barangay_id,

#      }
#     return render(request,'teacher/edit_student_details.html', context)
def EDIT_STUDENTINFORMATION(request, id):
    # keep it as a queryset
    admission = Admission.objects.filter(id=id)

    # since admission is a queryset, get the first item for student
    admission_obj = admission.first()

    custom_user = admission_obj.student_id if admission_obj else None
    student = Student.objects.filter(admin=custom_user).first() if custom_user else None

    program = Program.objects.all()
    programcategory = ProgramCategory.objects.filter(
        program_id__name='Accreditation and Equivalency Programs'
    )
    programtype = ProgramType.objects.filter(
        programcategory_id__programcategory_name='Accreditation and Equivalency (A&E) Program'
    )
    region = Region.objects.all()
    municipality = Municipality.objects.all()
    sy_id = request.GET.get('sy_id')

    selected_municipality_id = student.municipality_id_id if student else None
    selected_barangay_id = student.barangay_id_id if student else None
    
    context = {
        'admission': admission,  # stays iterable for template loop
        'program': program,
        'programcategory': programcategory,
        'programtype': programtype,
        'student': student,
        'municipality': municipality,
        'region': region,
        'sy_id': sy_id,
        'selected_municipality_id': selected_municipality_id,
        'selected_barangay_id': selected_barangay_id,
    }
    return render(request, 'teacher/edit_student_details.html', context)

@login_required(login_url='/')
def UPDATE_STUDENTINFOADMISSION(request, id):
    # Get the Admission using its primary key
    admission = get_object_or_404(Admission, id=id)
    student = get_object_or_404(Student, admin=admission.student_id)

    # Dropdown values (foreign keys, choices)
    municipalities = Municipality.objects.all()
    regions = Region.objects.all()
    provinces = Province.objects.all()
    barangays = Barangay.objects.all()
    school_years = School_Year.objects.all()
    programs = Program.objects.all()
    program_categories = ProgramCategory.objects.all()
    program_types = ProgramType.objects.all()
    learning_centers = Learning_Center.objects.all()
    interventions = Intervention.objects.all()
    modes = ModeofDelivery.objects.all()

    selected_municipality_id = student.municipality_id_id if student else None
    selected_barangay_id = student.barangay_id_id if student else None

    if request.method == "POST":

             # --- Update CustomUser (linked to Student) ---
        student.admin.first_name = request.POST.get("first_name")
        student.admin.last_name = request.POST.get("last_name")
        student.admin.email = request.POST.get("email")
        
        profile_pic = request.FILES.get("profile_pic")
        if profile_pic:
            student.admin.profile_pic = profile_pic
            
        student.admin.save()
        
        student.lrn = request.POST.get("lrn")
        student.middlename = request.POST.get("middlename")
        student.extension_name = request.POST.get("extension_name")
        student.gender = request.POST.get("gender")
        student.dob = request.POST.get("dob") or None
        student.placebirth = request.POST.get("placebirth")
        student.religion = request.POST.get("religion")
        student.civil_status = request.POST.get("civil_status")
        student.mother_tongue = request.POST.get("mother_tongue")
        student.f_lname = request.POST.get("f_lname")
        student.f_fname = request.POST.get("f_fname")
        student.f_mname = request.POST.get("f_mname")
        student.f_occupation = request.POST.get("f_occupation")
        student.m_lname = request.POST.get("m_lname")
        student.m_fname = request.POST.get("m_fname")
        student.m_mname = request.POST.get("m_mname")
        student.m_occupation = request.POST.get("m_occupation")
        student.g_lname = request.POST.get("g_lname") 
        student.g_fname = request.POST.get("g_fname")
        student.g_mname = request.POST.get("g_mname")
        student.g_occupation = request.POST.get("g_occupation")
        student.region_id_id = request.POST.get("region_id")
        student.province_id_id = request.POST.get("province_id")
        student.municipality_id_id = request.POST.get("municipality_id")
        student.barangay_id_id = request.POST.get("barangay_id")
        student.mobile_no = request.POST.get("mobile_no")
        student.pwd = request.POST.get("pwd") or None
        student.pwd_type = request.POST.get("pwdtype")
        student.pwd_id = request.POST.get("pwdid") or None
        student.fourps = request.POST.get("fourps") or None
        student.fourps_no = request.POST.get("fourps_no")
        student.indigenous = request.POST.get("indigenous") or None
        student.indigenous_name = request.POST.get("indigenous_name")

        # --- Update Admission fields ---
        # admission.sy_id_id = request.POST.get("sy_id")
            # --- Compute age if DOB is available ---
        dob_str = request.POST.get("dob")
        if dob_str:
            try:
                # Convert string (from input) to date object
                dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
                today = date.today()
                age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
                admission.student_age = age
                student.dob = dob  # ensure the student's dob is saved as a proper date
            except ValueError:
                admission.student_age = None
        else:
            admission.student_age = None
    
        admission.municipality_id_id = request.POST.get("municipality_id")      
   
        admission.elem_grade_level = request.POST.get("elem_grade_level") or None
        admission.jhs_grade_level = request.POST.get("jhs_grade_level") or None
        admission.shs_grade_level = request.POST.get("shs_grade_level") or None
        admission.reason_not_attending = request.POST.get("reason_not_attending")
        admission.reason_not_attending_others = request.POST.get("reason_not_attending_others")
        admission.als_program_attended = request.POST.get("als_program_attended") or None
        admission.als_programtype_attended = request.POST.get("als_programtype_attended") or None
        admission.als_program_completed = request.POST.get("als_program_completed") or None
        admission.als_program_reason_uncompleted = request.POST.get("als_program_reason_uncompleted") or None
        admission.distance_home_school = request.POST.get("distance_home_school") or None
        admission.travel_time = request.POST.get("travel_time") or None
        admission.transportation_type = request.POST.get("transportation_type")
        admission.days_available = request.POST.get("days_available") or None

        # Days & Time availability
    # --- Monday ---
        admission.mon_available = 1 if request.POST.get("mon_available") == "on" else 0
        admission.mon_start = request.POST.get("mon_start") or None
        admission.mon_end = request.POST.get("mon_end") or None

        # --- Tuesday ---
        admission.tue_available = 1 if request.POST.get("tue_available") == "on" else 0
        admission.tue_start = request.POST.get("tue_start") or None
        admission.tue_end = request.POST.get("tue_end") or None

        # --- Wednesday ---
        admission.wed_available = 1 if request.POST.get("wed_available") == "on" else 0
        admission.wed_start = request.POST.get("wed_start") or None
        admission.wed_end = request.POST.get("wed_end") or None

        # --- Thursday ---
        admission.thu_available = 1 if request.POST.get("thu_available") == "on" else 0
        admission.thu_start = request.POST.get("thu_start") or None
        admission.thu_end = request.POST.get("thu_end") or None

        # --- Friday ---
        admission.fri_available = 1 if request.POST.get("fri_available") == "on" else 0
        admission.fri_start = request.POST.get("fri_start") or None
        admission.fri_end = request.POST.get("fri_end") or None

        # --- Saturday ---
        admission.sat_available = 1 if request.POST.get("sat_available") == "on" else 0
        admission.sat_start = request.POST.get("sat_start") or None
        admission.sat_end = request.POST.get("sat_end") or None

        # --- Sunday ---
        admission.sun_available = 1 if request.POST.get("sun_available") == "on" else 0
        admission.sun_start = request.POST.get("sun_start") or None
        admission.sun_end = request.POST.get("sun_end") or None


        # Modes of delivery
        admission.mode_id_id = request.POST.get("mode_id")
        # --- Modes of delivery ---
        admission.mode_blended = 1 if request.POST.get("mode_blended") == "on" else 0
        admission.mode_online = 1 if request.POST.get("mode_online") == "on" else 0
        admission.mode_homeschooling = 1 if request.POST.get("mode_homeschooling") == "on" else 0
        admission.mode_modular_print = 1 if request.POST.get("mode_modular_print") == "on" else 0
        admission.mode_modular_digital = 1 if request.POST.get("mode_modular_digital") == "on" else 0
        admission.mode_rbt = 1 if request.POST.get("mode_rbt") == "on" else 0
        admission.mode_tv = 1 if request.POST.get("mode_tv") == "on" else 0


       # admission.student_age = request.POST.get("student_age") or None
        admission.prev_learning_center_id_id = request.POST.get("prev_learning_center_id")
        # admission.admission_status = request.POST.get("admission_status")
        admission.transfer = request.POST.get("transfer")
        admission.transfer_history = request.POST.get("transfer_history")
        admission.type_school_attended = request.POST.get("type_school_attended") or None
        admission.internet_access = request.POST.get("internet_access") or None

        # Save both
        student.save()
        admission.save()

        messages.success(request, "Student and Admission details updated successfully.")
        return redirect("update_studentinfoadmission", id=admission.id)
       

    context = {
        "student": student,
        "admission": admission,
        "municipalities": municipalities,
        "regions": regions,
        "provinces": provinces,
        "barangays": barangays,
        "school_years": school_years,
        "programs": programs,
        "program_categories": program_categories,
        "program_types": program_types,
        "learning_centers": learning_centers,
        "interventions": interventions,
        "modes": modes,
        'selected_municipality_id': selected_municipality_id,
        'selected_barangay_id': selected_barangay_id,
    }
    return render(request, "teacher/edit_student_details.html", context)

def TRANSFER_STUDENTADMISSION(request, id):

    admission = Admission.objects.get(id = id)
    region = Region.objects.all()
    #student = Student.objects.all()
    sy_id = request.GET.get('sy_id') 
    
    context = {
       'admission':admission,
       'region':region,
       'sy_id': sy_id,
  
     }
    return render(request,'teacher/edit_admission_transfer.html', context)

def UPDATETRANSFER_STUDENTADMISSION(request):
    
  if request.method == "POST":
        admission_id = request.POST.get('admission_id')
        learning_center_id = request.POST.get('learning_center_id')
        municipality_id = request.POST.get('municipality_id')
        sy_id = request.POST.get('sy_id')
        transfer_comment = request.POST.get('transfer_comment')
        c_learning_center_id = request.POST.get('c_learning_center')
        c_learning_center = request.POST.get('c_learning_center_name')
        current_district = request.POST.get('current_district')
        current_teacher = request.POST.get('current_teacher')
        
                
                     # Get the current date and time
        current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted_comment = f"Date: {current_datetime}\nCLC: {c_learning_center}\nDistrict: {current_district}\nTeacher: {current_teacher}\nStatus: Transfer-OUT\nRemarks: {transfer_comment}"
        
        if not sy_id:
            return HttpResponseBadRequest("'sy_id' is missing")

        try:
            sy_id = int(sy_id)
        except ValueError:
            return HttpResponseBadRequest("'sy_id' must be an integer")
        
        status = "PENDING"
        
        studentadmission = Admission.objects.get(id = admission_id)
        studentadmission.learning_center_id_id = learning_center_id
        studentadmission.municipality_id_id = municipality_id
        studentadmission.transfer = status
        studentadmission.prev_learning_center_id_id = c_learning_center_id
        if studentadmission.transfer_history:
            studentadmission.transfer_history += f"\n\n{formatted_comment}"
        else:
            studentadmission.transfer_history = formatted_comment
            
        studentadmission.save()
        messages.success(request, 'Student successfully transfer')
        
        # Redirect with the sy_id parameter
        url = reverse('view_studentadmission') + f'?sy_id={sy_id}'
        return redirect(url)
    
def CANCEL_TRANSFER(request, id):

    admission = Admission.objects.get(id = id)
      
    context = {
       'admission':admission,
      
     }
    return render(request,'teacher/edit_admission_transfer_cancel.html', context)


def SAVE_CANCEL_TRANSFER(request):
    if request.method == "POST":
        admission_id = request.POST.get('admission_id')
        transfer_comment = request.POST.get('transfer_comment')
        c_learning_center_id = request.POST.get('c_learning_center')
        prev_learning_center_id = request.POST.get('prev_learning_center')
        prev_learning_center_name = request.POST.get('prev_learning_center_name')
        prev_district = request.POST.get('prev_current_district')
        prev_teacher = request.POST.get('prev_current_teacher')
        
        # Debugging statements
        # print(f"admission_id: {admission_id}")
        # print(f"transfer_comment: {transfer_comment}")
        # print(f"c_learning_center_id: {c_learning_center_id}")
        # print(f"prev_learning_center_id: {prev_learning_center_id}")
        # print(f"prev_learning_center_name: {prev_learning_center_name}")
        # print(f"prev_district: {prev_district}")
        # print(f"prev_teacher: {prev_teacher}")
        
        # Validate parameters
        if not admission_id or not prev_learning_center_id or not c_learning_center_id:
            return HttpResponseBadRequest("Missing required parameters")
        
        try:
            admission_id = int(admission_id)
        except ValueError:
            return HttpResponseBadRequest("Invalid admission_id")

        # Get the current date and time
        current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted_comment = f"Date: {current_datetime}\nCLC: {prev_learning_center_name}\nDistrict: {prev_district}\nTeacher: {prev_teacher}\nStatus: CANCEL Transfer-OUT\nRemarks: {transfer_comment}"
        
        try:
            studentadmission = Admission.objects.get(id=admission_id)
            studentadmission.learning_center_id_id = prev_learning_center_id
            studentadmission.transfer = ""  # Set the appropriate transfer status here
            studentadmission.prev_learning_center_id_id = c_learning_center_id
            
            if studentadmission.transfer_history:
                studentadmission.transfer_history += f"\n\n{formatted_comment}"
            else:
                studentadmission.transfer_history = formatted_comment
                
            studentadmission.save()
            messages.success(request, 'Successfully canceled transfer')
            
            # Redirect to the appropriate view
            url = reverse('view_transferout')
            return redirect(url)
        
        except Admission.DoesNotExist:
            return HttpResponseBadRequest("Admission not found")
        
        except Exception as e:
            # Log the exception for debugging purposes
            print(f"Error: {e}")
            return HttpResponseBadRequest("An error occurred while processing the request")
    
    return render(request, 'teacher/edit_admission_transfer_cancel.html')

def DECLINE_TRANSFER_ADMISSION(request, id):

    admission = Admission.objects.get(id = id)
      
    context = {
       'admission':admission,
      
     }
    return render(request,'teacher/edit_admission_transfer_decline.html', context)


def SAVE_DECLINE_TRANSFER_ADMISSION(request):
    if request.method == "POST":
        admission_id = request.POST.get('admission_id')
       # transfer_history = request.POST.get('transfer_history')
        transfer_comment = request.POST.get('transfer_comment')
        current_teacher = request.POST.get('current_teacher')
        learning_center = request.POST.get('learning_center_name')
        current_district = request.POST.get('current_district')
        learning_center_id = request.POST.get('learning_center_id')
        prev_learning_center_id = request.POST.get('prev_learning_center_id')
        
             # Get the current date and time
        current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
             # Format the comment with the current date and time on separate lines
        formatted_comment = f"Date: {current_datetime}\nCLC: {learning_center}\nDistrict: {current_district}\nTeacher: {current_teacher}\nStatus: DECLINE Transfer IN\nRemarks: {transfer_comment}"
        
        studentadmission = Admission.objects.get(id = admission_id)
         # Append transfer_comment to transfer_history with a newline character
        if studentadmission.transfer_history:
            studentadmission.transfer_history += f"\n\n{formatted_comment}"
        else:
            studentadmission.transfer_history = formatted_comment

        studentadmission.transfer = ""
        studentadmission.learning_center_id_id = prev_learning_center_id
        studentadmission.prev_learning_center_id_id = learning_center_id
        
        studentadmission.save()
        messages.success(request, 'Transfer successfully updated')
        
        # Redirect with the sy_id parameter
        url = reverse('view_transferin') 
        return redirect(url)
    
    return render(request,'teacher/edit_admission_transfer_accept.html')
    
@login_required(login_url='/')
def VIEW_TRANSFERIN(request):
    if request.method == "GET":
        sy_id = request.GET.get('sy_id')
        learning_center_id = request.GET.get('learning_center')
        programtype_id = request.GET.get('programtype')  
        status = request.GET.get('status')  # Add status filter

     
          # Get the logged-in user
        user = request.user
        
        # Retrieve the learning centers associated with the logged-in faculty
        if user.user_type == '2':  # Assuming '2' is for faculty
            learning_centers = Learning_Center.objects.filter(faculty_id=user)
        else:
            learning_centers = Learning_Center.objects.none()

        # Filter admissions by school year and learning center
        admission = Admission.objects.filter(learning_center_id__in=learning_centers, transfer="PENDING")
    
        
        if learning_center_id:
            try:
                learning_center_id = int(learning_center_id)
                admission = admission.filter(learning_center_id=learning_center_id)
            except ValueError:
                # Handle the case where learning_center_id is not a valid integer
                return HttpResponseBadRequest("'learning_center' must be an integer")
        
        if programtype_id:
            try:
                programtype_id = int(programtype_id)
                admission = admission.filter(programtype_id=programtype_id)
            except ValueError:
                return HttpResponseBadRequest("'program' must be an integer")
            
        if status:
            admission = admission.filter(admission_status=status)   
            
        school_year = School_Year.objects.all()
        
        programtypes = ProgramType.objects.all()  # Retrieve all programs
        
        statuses = ["Registered", "Enrolled", "Dropped", "Completed"]  # Define statuses


        context = {
            'school_year': school_year,
            'admission': admission,
            'sy_id':sy_id,
            'learning_centers': learning_centers,
            'programtypes': programtypes,
            'statuses': statuses,
            'selected_learning_center': learning_center_id ,
            'selected_programtype': programtype_id,  # Pass the selected program ID
            'selected_status': status,
            'has_transferin':admission.count()
        }

        return render(request, 'teacher/view_student_transferin.html', context)
    else:
        return HttpResponseBadRequest("Invalid request method")

@login_required(login_url='/')
def VIEW_TRANSFEROUT(request):
    if request.method == "GET":
        sy_id = request.GET.get('sy_id')
        learning_center_id = request.GET.get('learning_center')
        programtype_id = request.GET.get('programtype')  
        status = request.GET.get('status')  # Add status filter

       
          # Get the logged-in user
        user = request.user
        
        # Retrieve the learning centers associated with the logged-in faculty
        if user.user_type == '2':  # Assuming '2' is for faculty
            learning_centers = Learning_Center.objects.filter(faculty_id=user)
        else:
            learning_centers = Learning_Center.objects.none()

        # Filter admissions by school year and learning center
        admission = Admission.objects.filter(prev_learning_center_id_id__in=learning_centers, transfer="PENDING")

        if learning_center_id:
            try:
                learning_center_id = int(learning_center_id)
                admission = admission.filter(learning_center_id=learning_center_id)
            except ValueError:
                # Handle the case where learning_center_id is not a valid integer
                return HttpResponseBadRequest("'learning_center' must be an integer")
        
        if programtype_id:
            try:
                programtype_id = int(programtype_id)
                admission = admission.filter(programtype_id=programtype_id)
            except ValueError:
                return HttpResponseBadRequest("'program' must be an integer")
            
        if status:
            admission = admission.filter(admission_status=status)   
            
        school_year = School_Year.objects.all()
        
        programtypes = ProgramType.objects.all()  # Retrieve all programs
        
        statuses = ["Registered", "Enrolled", "Dropped", "Completed"]  # Define statuses


        context = {
            'school_year': school_year,
            'admission': admission,
            'sy_id':sy_id,
            'learning_centers': learning_centers,
            'programtypes': programtypes,
            'statuses': statuses,
            'selected_learning_center': learning_center_id ,
            'selected_programtype': programtype_id,  # Pass the selected program ID
            'selected_status': status,
            'has_transferout':admission.count()  
        }

        return render(request, 'teacher/view_student_transferout.html', context)
    else:
        return HttpResponseBadRequest("Invalid request method")

def ACCEPT_TRANSFER_ADMISSION(request, id):

    admission = Admission.objects.get(id = id)
    
    
    context = {
       'admission':admission,


     }
    return render(request,'teacher/edit_admission_transfer_accept.html', context)

def SAVE_ACCEPT_TRANSFER(request):
    if request.method == "POST":
        admission_id = request.POST.get('admission_id')
       # transfer_history = request.POST.get('transfer_history')
        transfer_comment = request.POST.get('transfer_comment')
        current_teacher = request.POST.get('current_teacher')
        learning_center = request.POST.get('learning_center_name')
        current_district = request.POST.get('current_district')
        
             # Get the current date and time
        current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
             # Format the comment with the current date and time on separate lines
        formatted_comment = f"Date: {current_datetime}\nCLC: {learning_center}\nDistrict: {current_district}\nTeacher: {current_teacher}\nStatus: Accepted\nRemarks: {transfer_comment}"
        
        studentadmission = Admission.objects.get(id = admission_id)
         # Append transfer_comment to transfer_history with a newline character
        if studentadmission.transfer_history:
            studentadmission.transfer_history += f"\n\n{formatted_comment}"
        else:
            studentadmission.transfer_history = formatted_comment

        studentadmission.transfer = ""
        
        studentadmission.save()
        messages.success(request, 'Transfer successfully updated')
        
        # Redirect with the sy_id parameter
        url = reverse('view_transferin') 
        return redirect(url)
    
    return render(request,'teacher/edit_admission_transfer_accept.html')

# def UPDATE_STUDENTADMISSION(request):
#     if request.method == "POST":
#         status = request.POST.get('status')
#         program_id = request.POST.get('program_id')
#         programcategory_id = request.POST.get('programcategory_id')
#         programtype_id = request.POST.get('programtype_id')
#         admission_id = request.POST.get('admission_id')
#         sy_id = request.POST.get('sy_id')
#         learning_center_id = request.POST.get('learning_center_id')
#         potential_status = request.POST.get('potential_status')
#         potential_date = request.POST.get('potential_date')
#         registered_status = request.POST.get('registered_status')
#         registered_date = request.POST.get('registered_date')
#         enrolledlis_status = request.POST.get('enrolledlis_status')
#         enrolledlis_date = request.POST.get('enrolledlis_date')
#         completer_status = request.POST.get('completer_status')
#         completer_date = request.POST.get('completer_date') 
#         noncompleter_status = request.POST.get('noncompleter_status')
#         noncompleter_date = request.POST.get('noncompleter_date')
#         aeregistrants_status = request.POST.get('aeregistrants_status')
#         aeregistrants_date = request.POST.get('aeregistrants_date')
#         aetesttaker_status = request.POST.get('aetesttaker_status')
#         aetesttaker_date = request.POST.get('aetesttaker_date')
#         passer_status = request.POST.get('passer_status')
#         passer_date = request.POST.get('passer_date')
#         nonpasser_status = request.POST.get('nonpasser_status')
#         nonpasser_date = request.POST.get('nonpasser_date')

#         if not sy_id:
#             return HttpResponseBadRequest("'sy_id' is missing")

#         try:
#             sy_id = int(sy_id)
#         except ValueError:
#             return HttpResponseBadRequest("'sy_id' must be an integer")
        
#         studentadmission = Admission.objects.get(id = admission_id)
#         studentadmission.program_id_id = program_id
#         studentadmission.programcategory_id_id = programcategory_id
#         studentadmission.programtype_id_id = programtype_id
#         studentadmission.admission_status = status
#         studentadmission.learning_center_id_id = learning_center_id
#         studentadmission.potential_status = potential_status
#         studentadmission.potential_date = potential_date or None
#         studentadmission.registered_status = registered_status
#         studentadmission.registered_date = registered_date or None
#         studentadmission.enrolledlis_status = enrolledlis_status
#         studentadmission.enrolledlis_date = enrolledlis_date or None
#         studentadmission.completer_status = completer_status
#         studentadmission.completer_date = completer_date or None
#         studentadmission.noncompleter_status = noncompleter_status
#         studentadmission.noncompleter_date = noncompleter_date or None
#         studentadmission.aeregistrants_status = aeregistrants_status
#         studentadmission.aeregistrants_date = aeregistrants_date or None
#         studentadmission.aetesttaker_status = aetesttaker_status
#         studentadmission.aetesttaker_date = aetesttaker_date or None
#         studentadmission.passer_status = passer_status
#         studentadmission.passer_date = passer_date or None
#         studentadmission.nonpasser_status = nonpasser_status
#         studentadmission.nonpasser_date = nonpasser_date or None

        
#         studentadmission.save()
#         messages.success(request, 'Admission successfully updated')
        
#         # Redirect with the sy_id parameter
#         url = reverse('view_studentadmission') + f'?sy_id={sy_id}'
#         return redirect(url)
    
#     return render(request,'teacher/edit_admission.html')
def UPDATE_STUDENTADMISSION(request):
    def get_int(value):
        return int(value) if value not in (None, "", "None") else None

    def get_date(value):
        return value or None

    if request.method == "POST":
        admission_id = request.POST.get('admission_id')
        sy_id = request.POST.get('sy_id')

        if not sy_id:
            return HttpResponseBadRequest("'sy_id' is missing")

        try:
            sy_id = int(sy_id)
        except ValueError:
            return HttpResponseBadRequest("'sy_id' must be an integer")

        studentadmission = Admission.objects.get(id=admission_id)

        # Foreign keys / general info
        studentadmission.admission_status = request.POST.get('status') or ""
        studentadmission.program_id_id = get_int(request.POST.get('program_id'))
        studentadmission.programcategory_id_id = get_int(request.POST.get('programcategory_id'))
        studentadmission.programtype_id_id = get_int(request.POST.get('programtype_id'))
        studentadmission.learning_center_id_id = get_int(request.POST.get('learning_center_id'))

        # ALS-related fields
        studentadmission.als_program_attended = get_int(request.POST.get('als_program_attended'))
        studentadmission.als_programtype_attended = request.POST.get('als_programtype_attended') or ""
        studentadmission.als_program_completed = get_int(request.POST.get('als_program_completed'))
        studentadmission.als_program_reason_uncompleted = request.POST.get('als_program_reason_uncompleted') or ""

        # Travel info
        studentadmission.distance_home_school = get_int(request.POST.get('distance_home_school'))
        studentadmission.travel_time = get_int(request.POST.get('travel_time'))
        studentadmission.transportation_type = request.POST.get('transportation_type') or ""

        # Milestones (status + dates)
        studentadmission.potential_status = get_int(request.POST.get('potential_status'))
        studentadmission.potential_date = get_date(request.POST.get('potential_date'))

        studentadmission.registered_status = get_int(request.POST.get('registered_status'))
        studentadmission.registered_date = get_date(request.POST.get('registered_date'))

        studentadmission.enrolledlis_status = get_int(request.POST.get('enrolledlis_status'))
        studentadmission.enrolledlis_date = get_date(request.POST.get('enrolledlis_date'))

        studentadmission.completer_status = get_int(request.POST.get('completer_status'))
        studentadmission.completer_date = get_date(request.POST.get('completer_date'))

        studentadmission.noncompleter_status = get_int(request.POST.get('noncompleter_status'))
        studentadmission.noncompleter_date = get_date(request.POST.get('noncompleter_date'))

        studentadmission.aeregistrants_status = get_int(request.POST.get('aeregistrants_status'))
        studentadmission.aeregistrants_date = get_date(request.POST.get('aeregistrants_date'))

        studentadmission.aetesttaker_status = get_int(request.POST.get('aetesttaker_status'))
        studentadmission.aetesttaker_date = get_date(request.POST.get('aetesttaker_date'))

        studentadmission.passer_status = get_int(request.POST.get('passer_status'))
        studentadmission.passer_date = get_date(request.POST.get('passer_date'))

        studentadmission.nonpasser_status = get_int(request.POST.get('nonpasser_status'))
        studentadmission.nonpasser_date = get_date(request.POST.get('nonpasser_date'))

        # Save
        studentadmission.save()
        messages.success(request, 'Admission successfully updated')

        url = reverse('view_studentadmission') + f'?sy_id={sy_id}'
        return redirect(url)

    return render(request, 'teacher/edit_admission.html')



@login_required(login_url='/')
# def DOWNLOADADMISSION(request):
#     # Get the school year ID from the request
#     sy_id = request.GET.get('sy_id')
#     learning_center_id = request.GET.get('learning_center')
#     program_id = request.GET.get('program')
#     status = request.GET.get('status')

#     if not sy_id:
#         # Handle the case where sy_id is missing
#         return HttpResponseBadRequest("Missing 'sy_id' parameter")

#     try:
#         # Convert sy_id to an integer if necessary
#         sy_id = int(sy_id)
#     except ValueError:
#         # Handle the case where sy_id is not a valid integer
#         return HttpResponseBadRequest("'sy_id' must be an integer")

#     # Get the logged-in user
#     user = request.user
    
#     # Retrieve the learning centers associated with the logged-in faculty
#     if user.user_type == '2':  # Assuming '2' is for faculty
#         learning_centers = Learning_Center.objects.filter(faculty_id=user)
#     else:
#         learning_centers = Learning_Center.objects.none()

#     # Filter admissions by school year and learning center
#     admissions = Admission.objects.filter(sy_id_id=sy_id, learning_center_id__in=learning_centers)

#     if learning_center_id:
#         try:
#             learning_center_id = int(learning_center_id)
#             admissions = admissions.filter(learning_center_id=learning_center_id)
#         except ValueError:
#             return HttpResponseBadRequest("'learning_center' must be an integer")

#     if program_id:
#         try:
#             program_id = int(program_id)
#             admissions = admissions.filter(program_id=program_id)
#         except ValueError:
#             return HttpResponseBadRequest("'program' must be an integer")

#     if status:
#         admissions = admissions.filter(admission_status=status)
        
#     # Create a BytesIO buffer to hold the Excel file
#     output = BytesIO()
    
#     # Create a new Excel workbook and add a worksheet
#     workbook = xlsxwriter.Workbook(output, {'in_memory': True})
#     worksheet = workbook.add_worksheet()

#     # Define the header row
#     headers = ['ID', 'Name', 'Gender', 'Age','Mobile No', 'Municipality', 'Learning Center', 'Program', 'Status']
    
#     # Write header row
#     for col, header in enumerate(headers):
#         worksheet.write(0, col, header)

#       # Initialize a list to store max column widths
#     col_widths = [len(header) for header in headers]
    
#     # Write data rows
#     for row, admission in enumerate(admissions, start=1):
#         student = admission.student_id
#         municipality = admission.municipality_id
#         learning_center = admission.learning_center_id
#         program = admission.programtype_id

#         # Check for None values and handle them
#         student_name = f"{student.first_name.upper()} {student.last_name.upper()}" if student else "N/A"
#         gender = student.student.gender if student and hasattr(student, 'student') and student.student.gender else "N/A"
#         student_age = admission.student_age if admission.student_age else "N/A"
#         mobile_no = student.student.mobile_no if student and hasattr(student, 'student') and student.student.mobile_no else "N/A"
#         municipality_name = municipality.municipality_name if municipality else "N/A"
#         learning_center_name = learning_center.lc_name if learning_center else "N/A"
#         program_name = program.programtype_name if program else "N/A"
#         admission_status = admission.admission_status if admission.admission_status else "N/A"

#     # Write each cell
#         row_data = [student.id if student else "N/A", student_name, gender, student_age, mobile_no,
#                     municipality_name, learning_center_name, program_name, admission_status]
        
#         for col, data in enumerate(row_data):
#             worksheet.write(row, col, data)
#             # Update column width if necessary
#             col_widths[col] = max(col_widths[col], len(str(data)))
        
#         # Set column widths based on the maximum length of the content
#         for col, width in enumerate(col_widths):
#             worksheet.set_column(col, col, width + 2)  # Adding 2 for padding

#     # Close the workbook to finalize it
#     workbook.close()
    
#     # Rewind the buffer to the beginning so it can be read from
#     output.seek(0)

#     # Create the response with the Excel file
#     response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
#     response['Content-Disposition'] = 'attachment; filename=students.xlsx'

#     return response

def DOWNLOADADMISSION(request):
    sy_id = request.GET.get('sy_id')
    learning_center_id = request.GET.get('learning_center')
    program_id = request.GET.get('program')
    status = request.GET.get('status')

    if not sy_id:
        return HttpResponseBadRequest("Missing 'sy_id' parameter")

    try:
        sy_id = int(sy_id)
    except ValueError:
        return HttpResponseBadRequest("'sy_id' must be an integer")

    user = request.user

    # ---------- BASE QUERYSET (by school year) ----------
    admissions = Admission.objects.filter(sy_id_id=sy_id)

    # ---------- FACULTY FILTERING ----------
    if user.user_type == '2':  # TEACHER / FACULTY
        # Option A: only by Admission.faculty_id
        # admissions = admissions.filter(faculty_id=user)

        # Option B: by Admission.faculty_id OR LC.faculty_id (more inclusive)
        admissions = admissions.filter(
            Q(faculty_id=user) | Q(learning_center_id__faculty_id=user)
        )
    else:
        # Non-teachers (HOD, admin, etc.) – no restriction
        pass

    # ---------- OPTIONAL FILTERS ----------
    if learning_center_id:
        try:
            learning_center_id = int(learning_center_id)
            admissions = admissions.filter(learning_center_id=learning_center_id)
        except ValueError:
            return HttpResponseBadRequest("'learning_center' must be an integer")

    if program_id:
        try:
            program_id = int(program_id)
            # you called it "program", but you're filtering ProgramType
            admissions = admissions.filter(programtype_id=program_id)
        except ValueError:
            return HttpResponseBadRequest("'program' must be an integer")

    if status:
        admissions = admissions.filter(admission_status=status)

    # ---------- EXCEL EXPORT ----------
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    headers = [
        'ID', 'Last Name', 'First Name', 'Gender', 'Age',
        'Mobile No', 'Municipality', 'Learning Center', 'Program', 'Status'
    ]
    for col, header in enumerate(headers):
        worksheet.write(0, col, header)

    col_widths = [len(header) for header in headers]

    for row, admission in enumerate(admissions, start=1):
        student = admission.student_id
        municipality = admission.municipality_id
        learning_center = admission.learning_center_id
        program = admission.programtype_id

        last_name = student.last_name.upper() if student and student.last_name else "N/A"
        first_name = student.first_name.upper() if student and student.first_name else "N/A"
        gender = getattr(student.student, 'gender', "N/A") if student and hasattr(student, 'student') else "N/A"
        student_age = admission.student_age or "N/A"
        mobile_no = getattr(student.student, 'mobile_no', "N/A") if student and hasattr(student, 'student') else "N/A"
        municipality_name = getattr(municipality, 'municipality_name', "N/A") if municipality else "N/A"
        learning_center_name = getattr(learning_center, 'lc_name', "N/A") if learning_center else "N/A"
        program_name = getattr(program, 'programtype_name', "N/A") if program else "N/A"
        admission_status = admission.admission_status or "N/A"

        row_data = [
            student.id if student else "N/A",
            last_name,
            first_name,
            gender,
            student_age,
            mobile_no,
            municipality_name,
            learning_center_name,
            program_name,
            admission_status,
        ]

        for col, data in enumerate(row_data):
            worksheet.write(row, col, data)
            col_widths[col] = max(col_widths[col], len(str(data)))

    # Adjust column widths
    for col, width in enumerate(col_widths):
        worksheet.set_column(col, col, width + 2)

    workbook.close()
    output.seek(0)

    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=students.xlsx'
    return response

@login_required(login_url='/')
def VIEWPDFADMISSION(request):
    # Get the school year ID from the request
    sy_id = request.GET.get('sy_id')
    
    learning_center_id = request.GET.get('learning_center')
    program_id = request.GET.get('program')
    status = request.GET.get('status')
    
    if not sy_id:
        return HttpResponseBadRequest("Missing 'sy_id' parameter")

    try:
        sy_id = int(sy_id)
    except ValueError:
        return HttpResponseBadRequest("'sy_id' must be an integer")

    user = request.user

    # Retrieve the learning centers associated with the logged-in faculty
    if user.user_type == '2':
        learning_centers = Learning_Center.objects.filter(faculty_id=user)
    else:
        learning_centers = Learning_Center.objects.none()

    admissions = Admission.objects.filter(sy_id_id=sy_id, learning_center_id__in=learning_centers)

    if learning_center_id:
        try:
            learning_center_id = int(learning_center_id)
            admissions = admissions.filter(learning_center_id=learning_center_id)
        except ValueError:
            return HttpResponseBadRequest("'learning_center' must be an integer")

    if program_id:
        try:
            program_id = int(program_id)
            admissions = admissions.filter(program_id=program_id)
        except ValueError:
            return HttpResponseBadRequest("'program' must be an integer")

    if status:
        admissions = admissions.filter(admission_status=status)
        
    # Create a buffer for the PDF
    buffer = BytesIO()

    # Create a PDF document object using ReportLab
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []

    # Paths to the logo images - using finders to get the actual path
    left_logo_path = finders.find('assets/img/als.jpg')
    right_logo_path = finders.find('assets/img/depedlogo.png')

    if left_logo_path:
        left_logo = Image(left_logo_path, width=1*inch, height=1*inch)
        left_logo.hAlign = 'LEFT'
    else:
        left_logo = Paragraph("Logo not found", getSampleStyleSheet()['Normal'])
    
    if right_logo_path:
        right_logo = Image(right_logo_path, width=1*inch, height=1*inch)
        right_logo.hAlign = 'RIGHT'
    else:
        right_logo = Paragraph("Logo not found", getSampleStyleSheet()['Normal'])

    # Create custom styles
    custom_styles = getSampleStyleSheet()
    custom_styles.add(ParagraphStyle(name='DeptHeader', fontSize=12, alignment=1))
    custom_styles.add(ParagraphStyle(name='AltHeader', fontSize=10, alignment=1))
    
    # Create a header table with logos and text
    header_table_data = [
        [left_logo, Paragraph("<strong>Department of Education</strong><br/>Alternative Learning System", custom_styles['DeptHeader']), right_logo]
    ]
    header_table = Table(header_table_data, colWidths=[1*inch, None, 1*inch])
    header_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (2, 0), 'MIDDLE')
    ]))

    elements.append(header_table)
    elements.append(Spacer(1, inch * 0.5))

    # Define table data
    data = [['ID', 'Name', 'Gender','Age','Mobile No', 'Municipality', 'Learning Center', 'Program', 'Status']]
    for admission in admissions:
        student_name = f"{admission.student_id.first_name.upper()} {admission.student_id.last_name.upper()}" if admission.student_id else "N/A"
        gender = admission.student_id.student.gender if admission.student_id and hasattr(admission.student_id, 'student') else "N/A"
        student_age = admission.student_age if admission.student_age else "N/A"
        mobile_no = admission.student_id.student.mobile_no if admission.student_id and hasattr(admission.student_id, 'student') else "N/A"
        municipality_name = admission.municipality_id.municipality_name if admission.municipality_id else "N/A"
        learning_center_name = admission.learning_center_id.lc_name if admission.learning_center_id else "N/A"
        program_name = admission.programtype_id.programtype_name if admission.programtype_id else "N/A"
        admission_status = admission.admission_status if admission.admission_status else "N/A"

        data.append([
            admission.student_id_id if admission.student_id else "N/A",
            student_name,
            student_age,
            gender,
            mobile_no,
            municipality_name,
            learning_center_name,
            program_name,
            admission_status
        ])

    # Create a table and style
    table = Table(data)
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)
    elements.append(table)

    # Build PDF document
    doc.build(elements)

    # Get PDF content from buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Create HTTP response with PDF content
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="students.pdf"'
    response.write(pdf)
    return response

@login_required(login_url='/')
def VIEW_ALLSTUDENTADMISSION(request):
        
          # Get the logged-in user
        user = request.user
        
        # Retrieve the learning centers associated with the logged-in faculty
        if user.user_type == '2':  # Assuming '2' is for faculty
            learning_centers = Learning_Center.objects.filter(faculty_id=user)
        else:
            learning_centers = Learning_Center.objects.none()

        # Filter admissions by school year and learning center
        admission = Admission.objects.filter(learning_center_id__in=learning_centers)

        context = {

            'admission': admission,
         }

        return render(request, 'teacher/view_allmystudent.html', context)
    
@login_required(login_url='/')
def VIEW_STUDENTDETAILS(request,id):
    admission = Admission.objects.filter(id = id)
    student = Student.objects.all()
    municipality = Municipality.objects.all()
    intervention = Intervention.objects.all()
    
    context = {
        'student':student,
        'admission':admission,
        'municipality':municipality,
        'intervention':intervention
   
    }
    return render(request, 'teacher/view_student_details.html', context)




@login_required(login_url='/')
def Teacher_ADD_STUDENT(request):
    region = Region.objects.all()
    mode_delivery = ModeofDelivery.objects.all()
    current_user = request.user.id
    school_year = School_Year.objects.all()
    learningcenter = Learning_Center.objects.filter(faculty_id=current_user, status='Active')
    admission_status = "Potential"

    if request.method == "POST":
        first_name = request.POST.get('first_name').upper()
        last_name = request.POST.get('last_name').upper()
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        gender = request.POST.get('gender')
        dob = request.POST.get('dob')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        mobile = request.POST.get('mobile')
        civil_status = request.POST.get('civil_status')
        learning_center_id = request.POST.get('learning_center_id')
        mode_id = request.POST.get('mode_id')
        sy_id = request.POST.get('sy_id')

        # Calculate student age
        birth_date = datetime.strptime(dob, '%Y-%m-%d').date()
        today = date.today()
        age = today.year - birth_date.year - (
            (today.month, today.day) < (birth_date.month, birth_date.day)
        )

        # Check duplicates
        if email and CustomUser.objects.filter(email=email).exists():
            messages.warning(request, 'Email is already taken')
            return redirect('teacher_add_student')
        if CustomUser.objects.filter(username=username).exists():
            messages.warning(request, 'Username is already taken')
            return redirect('teacher_add_student')

        # Create user
        user = CustomUser(
            first_name=first_name,
            last_name=last_name,
            username=username,
            email=email if email else None,
            user_type=3,
        )
        user.set_password(password)
        user.save()

        # Create student profile
        student = Student(
            admin=user,
            gender=gender,
            dob=dob,
            region_id_id=region_id,
            province_id_id=province_id,
            municipality_id_id=municipality_id,
            barangay_id_id=barangay_id,
            mobile_no=mobile,
            civil_status=civil_status
        )
        student.save()

        # Create admission record (without invalid fields)
        admission = Admission(
            learning_center_id_id=learning_center_id,
            mode_id_id=mode_id,
            sy_id_id=sy_id,
            admission_status=admission_status,
            student_age=age,
            municipality_id_id=municipality_id,
            student_id_id=user.id,
            faculty_id_id=current_user,
            potential_status = 1,
            potential_date = date.today()
        )
        admission.save()

        messages.success(request, f"{user.first_name} {user.last_name} is successfully added")
        return redirect('teacher_add_student')

    context = {
        'region': region,
        'mode_delivery': mode_delivery,
        'school_year': school_year,
        'learningcenter': learningcenter
    }

    return render(request, 'teacher/add_student.html', context)


@login_required(login_url='/')
def VIEWPDFADMISSION_ALL(request):
    # Get the school year ID from the request

    user = request.user

    # Retrieve the learning centers associated with the logged-in faculty
    if user.user_type == '2':
        learning_centers = Learning_Center.objects.filter(faculty_id=user)
    else:
        learning_centers = Learning_Center.objects.none()

    admissions = Admission.objects.filter(learning_center_id__in=learning_centers)

    # Create a buffer for the PDF
    buffer = BytesIO()

    # Create a PDF document object using ReportLab
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []

    # Paths to the logo images - using finders to get the actual path
    left_logo_path = finders.find('assets/img/als.jpg')
    right_logo_path = finders.find('assets/img/depedlogo.png')

    if left_logo_path:
        left_logo = Image(left_logo_path, width=1*inch, height=1*inch)
        left_logo.hAlign = 'LEFT'
    else:
        left_logo = Paragraph("Logo not found", getSampleStyleSheet()['Normal'])
    
    if right_logo_path:
        right_logo = Image(right_logo_path, width=1*inch, height=1*inch)
        right_logo.hAlign = 'RIGHT'
    else:
        right_logo = Paragraph("Logo not found", getSampleStyleSheet()['Normal'])

    # Create custom styles
    custom_styles = getSampleStyleSheet()
    custom_styles.add(ParagraphStyle(name='DeptHeader', fontSize=12, alignment=1))
    custom_styles.add(ParagraphStyle(name='AltHeader', fontSize=10, alignment=1))
    
    # Create a header table with logos and text
    header_table_data = [
        [left_logo, Paragraph("<strong>Department of Education</strong><br/>Alternative Learning System", custom_styles['DeptHeader']), right_logo]
    ]
    header_table = Table(header_table_data, colWidths=[1*inch, None, 1*inch])
    header_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (2, 0), 'MIDDLE')
    ]))

    elements.append(header_table)
    elements.append(Spacer(1, inch * 0.5))

    # Define table data
    data = [['ID', 'Name', 'Gender','Age' 'Mobile No', 'Municipality', 'Learning Center', 'Program', 'Status']]
    for admission in admissions:
        student_name = f"{admission.student_id.first_name.upper()} {admission.student_id.last_name.upper()}" if admission.student_id else "N/A"
        gender = admission.student_id.student.gender if admission.student_id and hasattr(admission.student_id, 'student') else "N/A"
        student_age = admission.student_age if admission.student_age else "N/A"
        mobile_no = admission.student_id.student.mobile_no if admission.student_id and hasattr(admission.student_id, 'student') else "N/A"
        municipality_name = admission.municipality_id.municipality_name if admission.municipality_id else "N/A"
        learning_center_name = admission.learning_center_id.lc_name if admission.learning_center_id else "N/A"
        program_name = admission.programtype_id.programtype_name if admission.programtype_id else "N/A"
        admission_status = admission.admission_status if admission.admission_status else "N/A"

        data.append([
            admission.student_id_id if admission.student_id else "N/A",
            student_name,
            student_age,
            gender,
            mobile_no,
            municipality_name,
            learning_center_name,
            program_name,
            admission_status
        ])

    # Create a table and style
    table = Table(data)
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)
    elements.append(table)

    # Build PDF document
    doc.build(elements)

    # Get PDF content from buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Create HTTP response with PDF content
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="students.pdf"'
    response.write(pdf)
    return response


@login_required(login_url='/')
def DOWNLOADADMISSION_ALL(request):
    # Get the logged-in user
    user = request.user
    
    # Retrieve the learning centers associated with the logged-in faculty
    if user.user_type == '2':  # Assuming '2' is for faculty
        learning_centers = Learning_Center.objects.filter(faculty_id=user)
    else:
        learning_centers = Learning_Center.objects.none()

    # Filter admissions by school year and learning center
    admissions = Admission.objects.filter(learning_center_id__in=learning_centers)

    # Create a BytesIO buffer to hold the Excel file
    output = BytesIO()
    
    # Create a new Excel workbook and add a worksheet
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    # Define the header row
    headers = ['ID', 'Name', 'Gender', 'Age', 'Mobile No', 'Municipality', 'Learning Center', 'Program', 'Status']
    
    # Write header row
    for col, header in enumerate(headers):
        worksheet.write(0, col, header)
    
    # Initialize a list to store max column widths
    col_widths = [len(header) for header in headers]

    # Write data rows
    for row, admission in enumerate(admissions, start=1):
        student = admission.student_id
        municipality = admission.municipality_id
        learning_center = admission.learning_center_id
        program = admission.programtype_id

        # Check for None values and handle them
        student_name = f"{student.first_name.upper()} {student.last_name.upper()}" if student else "N/A"
        gender = student.student.gender if student and hasattr(student, 'student') and student.student.gender else "N/A"
        student_age = admission.student_age if admission.student_age else "N/A"
        mobile_no = student.student.mobile_no if student and hasattr(student, 'student') and student.student.mobile_no else "N/A"
        municipality_name = municipality.municipality_name if municipality else "N/A"
        learning_center_name = learning_center.lc_name if learning_center else "N/A"
        program_name = program.programtype_name if program else "N/A"
        admission_status = admission.admission_status if admission.admission_status else "N/A"

        # Write each cell
        row_data = [student.id if student else "N/A", student_name, gender, student_age, mobile_no,
                    municipality_name, learning_center_name, program_name, admission_status]
        
        for col, data in enumerate(row_data):
            worksheet.write(row, col, data)
            # Update column width if necessary
            col_widths[col] = max(col_widths[col], len(str(data)))

    # Set column widths based on the maximum length of the content
    for col, width in enumerate(col_widths):
        worksheet.set_column(col, col, width + 2)  # Adding 2 for padding

    # Close the workbook to finalize it
    workbook.close()
    
    # Rewind the buffer to the beginning so it can be read from
    output.seek(0)

    # Create the response with the Excel file
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=students.xlsx'

    return response

@login_required(login_url='/')
def search_students_teacherview(request):
    query = request.GET.get('query', '')
    if query:
        admission = Admission.objects.filter(
            Q(student_id__first_name__icontains=query) |
            Q(student_id__last_name__icontains=query) |
            Q(student_id__email__icontains=query) 
          
        )
    else:
        admission = Admission.objects.all()
        
    context = {'admission': admission}
    html = render_to_string('teacher/includes/student_list_all.html', context)
    return JsonResponse({'html': html})

def ADD_LIVELIHOODPROGRAM(request):
    region = Region.objects.all()
    livelihoodcategory = LivelihoodCategory.objects.all()
    teacher = Teacher.objects.get(admin=request.user)

    municipality_id_default = teacher.municipality_id_id
    districts = District.objects.filter(municipality_id=municipality_id_default)

    if request.method == "POST":
        print("POST data:", request.POST)

        faculty = request.user

        livelihoodcategory_id = request.POST.get("livelihoodcategory_id")
        livelihoodprogram_id = request.POST.get("livelihoodprogram_id")

        program_start = request.POST.get("program_start")
        program_end = request.POST.get("program_end")
        venue = request.POST.get("venue")
        participant_male = request.POST.get("participant_male") or 0
        participant_female = request.POST.get("participant_female") or 0
        sponsor = request.POST.get("sponsor")
        municipality_id = request.POST.get("municipality_id")
        barangay_id = request.POST.get("barangay_id")
        district_id = request.POST.get("district_id")
        province_id = request.POST.get("province_id")
        region_id = request.POST.get("region_id")
        storage_link = request.POST.get("storage_link")

        if not livelihoodcategory_id or not livelihoodprogram_id:
            messages.error(request, "Please select category and program name.")
            return redirect("add_livelihoodprogram")

        if not province_id:
            messages.error(request, "Province ID is missing!")
            return redirect("add_livelihoodprogram")

        Livelihood.objects.create(
            livelihoodcategory_id_id=livelihoodcategory_id,
            livelihoodprogram_id_id=livelihoodprogram_id,
            region_id_id=region_id,
            province_id_id=province_id,
            municipality_id_id=municipality_id,
            barangay_id_id=barangay_id,
            district_id_id=district_id,
            faculty_id=faculty,
            program_start=program_start,
            program_end=program_end,
            venue=venue,
            participant_male=participant_male,
            participant_female=participant_female,
            sponsor=sponsor,
            storage_link=storage_link,
        )

        messages.success(request, "Program successfully added!")
        return redirect("add_livelihoodprogram")

    context = {
        "livelihoodcategory": livelihoodcategory,
        "districts": districts,
        "region": region,
    }
    return render(request, "teacher/add_livelihood.html", context)

def VIEW_LIVELIHOODPROGRAM(request):
    faculty = request.user

    livelihood = (
        Livelihood.objects
        .filter(faculty_id=faculty)
        .select_related("livelihoodcategory_id", "livelihoodprogram_id")
    )

    for participant in livelihood:
        participant.total_participants = (participant.participant_male or 0) + (participant.participant_female or 0)

    context = {
        "livelihood": livelihood,
        "faculty_id": faculty.id,
    }
    return render(request, "teacher/view_livelihood.html", context)


def EDIT_LIVELIHOODPROGRAM(request, id):
    region = Region.objects.all()
    livelihoodcategory = LivelihoodCategory.objects.all()
    teacher = Teacher.objects.get(admin=request.user)  
    
  
    
    try:
        livelihood = Livelihood.objects.get(id = id)
        selected_municipality_id = livelihood.municipality_id.id
        selected_barangay_id = livelihood.barangay_id.id
        districts = District.objects.filter(municipality_id=selected_municipality_id)
    except Livelihood.DoesNOtExist:
        return redirect('some-error-page')
       
    context = {
        'livelihood':livelihood,
        'districts':districts,
        'livelihoodcategory':livelihoodcategory,
        'region':region,
        'selected_municipality_id':selected_municipality_id,
        'selected_barangay_id':selected_barangay_id
        
    
    }
    # print(teacher)
    return render(request, 'teacher/edit_livelihood.html', context)

def UPDATE_LIVELIHOODPROGRAM(request):
    if request.method == "POST":
        livelihood_id = request.POST.get('livelihood_id')
        programcategory_id = request.POST.get('programcategory_id')
        programtype_name = request.POST.get('programtype_name')
        program_start = request.POST.get('program_start')
        program_end = request.POST.get('program_end')
        participant_male = request.POST.get('participant_male')
        participant_female = request.POST.get('participant_female')
        venue = request.POST.get('venue')
        sponsor = request.POST.get('sponsor')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        district_id = request.POST.get('district_id')
        storage_link = request.POST.get('storage_link')


         
        livelihood = Livelihood.objects.get(id = livelihood_id)
        livelihood.livelihoodcategory_id_id = programcategory_id
        livelihood.livelihood_name = programtype_name
        livelihood.program_start = program_start
        livelihood.program_end = program_end
        livelihood.participant_male = participant_male
        livelihood.participant_female = participant_female
        livelihood.venue = venue
        livelihood.sponsor = sponsor
        livelihood.region_id_id = region_id
        livelihood.province_id_id = province_id
        livelihood.municipality_id_id = municipality_id
        livelihood.barangay_id_id = barangay_id
        livelihood.district_id_id = district_id
        livelihood.storage_link = storage_link
  
        
        livelihood.save()
        messages.success(request, 'Livelihood & Skills Program successfully updated')
        return redirect('view_livelihoodprogram')
    return render(request, 'teacher/edit_livelihood.html')

def DELETE_LIVELIHOODPROGRAM(request, id):
    livelihood = Livelihood.objects.get(id = id)
    livelihood.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_livelihoodprogram')

@login_required(login_url='/')
def search_livelihoodprogram(request):
    query = request.GET.get('query', '').strip()
    faculty_id = request.user.id

    # Base queryset: only this teacher's livelihood records
    livelihood = (
        Livelihood.objects
        .filter(faculty_id=faculty_id)
        .select_related("livelihoodcategory_id", "livelihoodprogram_id")
    )

    if query:
        livelihood = livelihood.filter(
            Q(livelihoodprogram_id__program_name__icontains=query)  # ✅ replaced livelihood_name
            | Q(livelihoodcategory_id__livelihoodcategory_name__icontains=query)
            | Q(sponsor__icontains=query)
        )

    # Compute total participants for each row (used in templates)
    for item in livelihood:
        item.total_participants = (item.participant_male or 0) + (item.participant_female or 0)

    context = {"livelihood": livelihood}
    html = render_to_string("teacher/includes/livelihood_list.html", context, request=request)
    return JsonResponse({"html": html})

@login_required(login_url='/')
def DOWNLOADLIVELIHOOD_ALL(request):
    # Get the logged-in user
    user = request.user
    
    # Retrieve the learning centers associated with the logged-in faculty
    if user.user_type == '2':  # Assuming '2' is for faculty
        livelihood = Livelihood.objects.filter(faculty_id=user)
    else:
        livelihood = Livelihood.objects.none()

    # Create a BytesIO buffer to hold the Excel file
    output = BytesIO()
    
    # Create a new Excel workbook and add a worksheet
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    # Define the header row
    headers = ['Category', 'Program Name', 'Benefactor', 'Venue', 'Province', 'Municipality', 'Barangay', 'Date Start', 'Date End', 'Male Participant', 'Female Participant', 'Total']
    
    # Write header row
    for col, header in enumerate(headers):
        worksheet.write(0, col, header)
    
    # Initialize a list to store max column widths
    col_widths = [len(header) for header in headers]

    # Write data rows
    for row, livelihood in enumerate(livelihood, start=1):
        category = livelihood.livelihoodcategory_id
        category_name = category.livelihoodcategory_name if category else "N/A"
        livelihood_name = livelihood.livelihood_name if livelihood else "N/A"
        benefactor = livelihood.sponsor if livelihood else "N/A"
        venue = livelihood.venue if livelihood else "N/A"
        province = livelihood.province_id.province_name if livelihood else "N/A"
        municipality = livelihood.municipality_id.municipality_name if livelihood else "N/A"
        barangay = livelihood.barangay_id.barangay_name if livelihood else "N/A"
        
        # Format dates if they are not None
        program_start = livelihood.program_start.strftime('%m/%d/%Y') if livelihood.program_start else "N/A"
        program_end = livelihood.program_end.strftime('%m/%d/%Y') if livelihood.program_end else "N/A"
        
        participant_male = livelihood.participant_male if livelihood else "N/A"
        participant_female = livelihood.participant_female if livelihood else "N/A"
        
        # Calculate total participants
        total_participants = participant_male + participant_female

        row_data = [category_name, livelihood_name, benefactor, venue, province, municipality, barangay,
                    program_start, program_end, participant_male, participant_female, total_participants]
        
        for col, data in enumerate(row_data):
            worksheet.write(row, col, data)
            # Update column width if necessary
            col_widths[col] = max(col_widths[col], len(str(data)))

    # Set column widths based on the maximum length of the content
    for col, width in enumerate(col_widths):
        worksheet.set_column(col, col, width + 2)  # Adding 2 for padding

    # Close the workbook to finalize it
    workbook.close()
    
    # Rewind the buffer to the beginning so it can be read from
    output.seek(0)

    # Create the response with the Excel file
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=livelihood.xlsx'

    return response

def REGISTRATION_TEACHER(request):
    region = Region.objects.all()
    province = Province.objects.all()
   
    if request.method == "POST":
        profile_pic = request.FILES.get('profile_pic')
        first_name = request.POST.get('first_name').upper()
        last_name = request.POST.get('last_name').upper()
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        gender = request.POST.get('gender')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        province_id = request.POST.get('province_id')
        region_id = request.POST.get('region_id')
        district_id = request.POST.get('district_id')
        mobile = request.POST.get('mobile')
        
        if  CustomUser.objects.filter(email=email).exists():
             messages.warning(request,'Email is aleady taken')
             return redirect('add_student')
        if  CustomUser.objects.filter(username=username).exists():
             messages.warning(request,'Username is aleady taken')
             return redirect('add_student')     
        else:
            user = CustomUser(
                first_name = first_name,
                last_name = last_name,
                username = username,
                email = email,
                profile_pic = profile_pic,  
                user_type = 2,
            )        
            user.set_password(password)
            user.save()
            
            teacher = Teacher (
                admin = user,
                gender = gender,
                mobile = mobile,
                district_id_id = district_id,
                municipality_id_id = municipality_id,
                barangay_id_id = barangay_id,
                province_id_id = province_id,
                region_id_id = region_id
             

            )
            teacher.save()
            
           
            login_link = reverse('login')  # Assuming 'login' is the name of your login URL pattern
            login_message = f'{user.first_name} {user.last_name} is successfully registered. <a href="{login_link}">Click here to login.</a>'
            # return redirect('login')
            messages.success(request, mark_safe(login_message))
            return redirect('registration_teacher')
    

    context = {
        'region': region,
        'province': province
    }
    return render(request, 'registration_teacher.html', context)

def ADD_LEARNINGCENTER_TEACHER(request):
    region = Region.objects.all()
    user = request.user.id
    teacher = Teacher.objects.get(admin_id=user)
    selected_municipality = teacher.municipality_id_id

    
    district = District.objects.filter(municipality_id=selected_municipality)
    sector = Sector.objects.all()
 

    if request.method == "POST":
        clc_no = request.POST.get('clc_no')
        clc_type = request.POST.get('clc_type')
        lc_name = request.POST.get('lc_name')
        lc_location = request.POST.get('lc_location')
        district_id = request.POST.get('district_id')
        #faculty_id = request.POST.get(user)
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        sector_id = request.POST.get('sector_id')
        status = request.POST.get('status')
             
        #district = District.objects.get(id = district_id)
          
        learningcenter = Learning_Center(
                clc_no = clc_no,
                clc_type = clc_type,
                lc_name = lc_name, 
                lc_location = lc_location,
                district_id_id= district_id,
                faculty_id_id=user,
                municipality_id_id= municipality_id,
                barangay_id_id = barangay_id,
                province_id_id = province_id,
                region_id_id = region_id,
                sector_id_id = sector_id,
                status = status
                 
            )            
        learningcenter.save()
        messages.success(request, learningcenter.lc_name + " is successfully added")
        return redirect('add_learningcenter_teacher')
    
    context = {
        'district': district,
        'sector':sector,
        'region':region,
        'teacher':teacher,
        'selected_municipality':selected_municipality
    }
    
    return render(request, 'teacher/add_learningcenter.html', context)



def VIEW_LEARNINGCENTER_TEACHER(request):
    user = request.user.id

    # municipalities = Municipality.objects.filter(province_id__province_name='Pampanga')
  
    learningcenter = Learning_Center.objects.filter(faculty_id=user)
   
    
    context = {
        'learningcenter':learningcenter,
   
    }
    # print(teacher)
    return render(request, 'teacher/view_learningcenter.html', context)

def EDIT_LEARNINGCENTER_TEACHER(request, id):
    region = Region.objects.all()

    try:
        learningcenter = Learning_Center.objects.get(id = id)
    except Learning_Center.DoesNotExist:
        return redirect('some-error-page')
    
    
    selected_municipality_id = learningcenter.municipality_id_id
    selected_barangay_id = learningcenter.barangay_id_id
    district = District.objects.filter(municipality_id=selected_municipality_id)
    teacher = Teacher.objects.filter(municipality_id=selected_municipality_id)
    
    selected_teacher_id = learningcenter.faculty_id_id
    print(selected_teacher_id)
    context = {
        'learningcenter':learningcenter,
        'teacher':teacher,
        'region':region,
        'selected_municipality_id': selected_municipality_id,
        'selected_barangay_id': selected_barangay_id,
        'district':district,
        'selected_teacher_id':selected_teacher_id
        
    }
    
    return render(request,'teacher/edit_learningcenter.html', context)

def UPDATE_LEARNINGCENTER_TEACHER(request):
    if request.method == "POST":
        learningcenter_id = request.POST.get('learningcenter_id')
        lc_name = request.POST.get('lc_name')
        lc_location = request.POST.get('lc_location')
        district_id = request.POST.get('district_id')
        municipality_id = request.POST.get('municipality_id')
        clc_no = request.POST.get('clc_no')
        clc_type = request.POST.get('clc_type')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        barangay_id = request.POST.get('barangay_id')
        # sector_id = request.POST.get('sector_id')
        status = request.POST.get('status')

        learningcenter = get_object_or_404(Learning_Center, id=learningcenter_id)

        try:
            # 🔍 Resolve all foreign keys explicitly
            region = get_object_or_404(Region, pk=region_id)
            province = get_object_or_404(Province, pk=province_id)
            municipality = get_object_or_404(Municipality, pk=municipality_id)
            barangay = get_object_or_404(Barangay, pk=barangay_id)
            district = get_object_or_404(District, pk=district_id)
            # sector = get_object_or_404(Sector, pk=sector_id)

            # If you want: ensure current user really exists as CustomUser (it should)
            faculty_user = get_object_or_404(CustomUser, pk=request.user.id)

        except Exception as e:
            # This will help you see EXACTLY which FK is invalid during debugging
            messages.error(request, f"Invalid foreign key value: {e}")
            return redirect('view_learningcenter_teacher')

        # ✅ Now assign objects to FK fields
        learningcenter.clc_no = clc_no
        learningcenter.clc_type = clc_type
        learningcenter.lc_name = lc_name
        learningcenter.lc_location = lc_location

        learningcenter.region_id = region
        learningcenter.province_id = province
        learningcenter.municipality_id = municipality
        learningcenter.barangay_id = barangay
        learningcenter.district_id = district
        # learningcenter.sector_id = sector

        learningcenter.faculty_id = faculty_user   # FK to CustomUser
        learningcenter.status = status

        learningcenter.save()
        messages.success(request, 'Learning Center successfully updated')
        return redirect('view_learningcenter_teacher')

    return render(request, 'teacher/edit_learningcenter.html')

def DELETE_LEARNINGCENTER_TEACHER(request, id):
    learningcenter = Learning_Center.objects.get(id = id)
    learningcenter.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_learningcenter_teacher')


def EDIT_STUDENT(request, id):
    region = Region.objects.all()

    # id here is CustomUser.id
    student = get_object_or_404(Student, admin_id=id)

    sy_id = request.GET.get('sy_id')  # <-- get from URL query

    selected_municipality_id = student.municipality_id_id
    selected_barangay_id = student.barangay_id_id
    
    context = {
        'student': student,
        'region': region,
        'selected_municipality_id': selected_municipality_id,
        'selected_barangay_id': selected_barangay_id,
        'sy_id': sy_id,   # <-- pass to template
    }
    return render(request, 'teacher/edit_student.html', context)

def UPDATE_STUDENT(request):
    if request.method == "POST":
        student_id = request.POST.get('student_id')
        sy_id = request.POST.get('sy_id')       
        
        if not sy_id:
            return HttpResponseBadRequest("'sy_id' is missing")

        try:
            sy_id_int = int(sy_id)
        except ValueError:
            return HttpResponseBadRequest("'sy_id' must be an integer")
        
           # <-- get sy_id from form
        print(student_id)
        profile_pic = request.FILES.get("profile_pic")
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        mobile  = request.POST.get('mobile')
        
        user = CustomUser.objects.get(id=student_id)
        
        user.first_name = first_name
        user.last_name = last_name
        user.username = username
        user.email = email
                
        if password !=None and password != "":
            user.set_password(password)
            
        if profile_pic !=None and profile_pic != "":
            user.profile_pic = profile_pic
        user.save()
        
        student = Student.objects.get(admin = student_id)
        student.municipality_id_id = municipality_id
        student.barangay_id_id = barangay_id
        student.mobile_no = mobile
        
        student.save()
        
        messages.success(request,'Record are successfully updated')

        url = reverse('view_studentadmission') + f'?sy_id={sy_id_int}'
        return redirect(url)
    
        
    return render(request,'teacher/edit_student.html')

def export_student_admission_excel(request):
    selected_sy_id = request.GET.get("sy_id") or request.POST.get("sy_id")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Admissions"

    headers = [
        "LRN", "Last Name","First Name", "Middle Name", "Extension Name",
        "Gender", "Date of Birth", "Age", "Place of Birth", "Religion",
        "Civil Status", "Mother Tongue", "Mobile No",
        "Father's Name", "Father's Occupation",
        "Mother's Name", "Mother's Occupation",
        "Guardian's Name", "Guardian's Occupation",
        "Region", "Province", "Municipality", "Barangay",
        "PWD", "PWD Type", "PWD ID",
        "4Ps Member", "4Ps No",
        "Indigenous", "Indigenous Name",
        "Elementary Grade Level", "JHS Grade Level", "SHS Grade Level",
        "Reason Not Attending", "Reason Others",
        "ALS Program Attended", "ALS Program Type", "ALS Completed",
        "Reason Uncompleted", "Distance (km)", "Travel Time", "Transportation",
        "Days Available",
        "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun",
        "Mode of Delivery (Blended)", "Online", "Homeschooling",
        "Modular Print", "Modular Digital", "RBT", "TV",
        "Previous Learning Center", "Transfer", "Transfer History",
        "Type of School Attended", "Internet Access"
    ]
    ws.append(headers)



    admissions = Admission.objects.select_related(
        "student_id", "municipality_id", "learning_center_id", "program_id",
        "programcategory_id", "programtype_id", "mode_id", "faculty_id", "sy_id",
    )

    user = request.user

    # --- Restrict by logged-in user type / faculty ---
    # user_type choices: 1=HOD, 2=TEACHER, 3=STUDENT
    if not user.is_superuser:
        if user.user_type == "2":  # TEACHER
            # only see admissions assigned to this faculty
            admissions = admissions.filter(faculty_id=user)
        elif user.user_type == "3":  # STUDENT
            return HttpResponseForbidden("You are not allowed to export admissions data.")
        # HOD ("1") falls through and sees all, or you can add custom HOD logic here.
        
    # --- Filter by current school year ---
    if selected_sy_id:
        admissions = admissions.filter(sy_id=selected_sy_id)

    # --- Preload Students ---
    students = {
        s.admin_id: s
        for s in Student.objects.select_related(
            "region_id", "province_id", "municipality_id", "barangay_id", "admin"
        )
    }

    # Helper functions to match frontend display
    def yesno(value):
        if value == 1:
            return "Yes"
        elif value == 0:
            return "No"
        return ""

    def grade_label(level, mapping):
        return mapping.get(level, "")

    elem_map = {
        99: "Did not attend", 0: "Kinder", 1: "Grade-1", 2: "Grade-2",
        3: "Grade-3", 4: "Grade-4", 5: "Grade-5", 6: "Grade-6"
    }
    jhs_map = {
        99: "Did not attend", 7: "Grade-7", 8: "Grade-8", 9: "Grade-9", 10: "Grade-10"
    }
    shs_map = {
        99: "Did not attend", 11: "Grade-11"
    }

    distance_map = {
        7: "20.1 km and above", 6: "18 - 20 km", 5: "15 - 17.9 km",
        4: "10.1 - 14.9 km", 3: "8 - 10 km", 2: "4 - 7.9 km", 1: "1 - 3.9 km"
    }

    travel_map = {
        4: "more than 1 hour", 3: "30 minutes - 1 hour",
        2: "15 minutes - 30 minutes", 1: "less than 15 minutes"
    }

    type_school_map = {1: "Public", 2: "Private"}

    for admission in admissions:
        student = students.get(admission.student_id_id)
        if not student:
            continue

        ws.append([
            student.lrn or "",
            student.admin.last_name or "",
            student.admin.first_name or "",
            student.middlename or "",
            student.extension_name or "",
            student.gender or "",
            student.dob.strftime("%Y-%m-%d") if student.dob else "",
            admission.student_age or "",
            student.placebirth or "",
            student.religion or "",
            student.civil_status or "",
            student.mother_tongue or "",
            student.mobile_no or "",
            f"{student.f_fname or ''} {student.f_mname or ''} {student.f_lname or ''}".strip(),
            student.f_occupation or "",
            f"{student.m_fname or ''} {student.m_mname or ''} {student.m_lname or ''}".strip(),
            student.m_occupation or "",
            f"{student.g_fname or ''} {student.g_mname or ''} {student.g_lname or ''}".strip(),
            student.g_occupation or "",
            student.region_id.region_name if student.region_id else "",
            student.province_id.province_name if student.province_id else "",
            student.municipality_id.municipality_name if student.municipality_id else "",
            student.barangay_id.barangay_name if student.barangay_id else "",
            yesno(student.pwd),
            student.pwd_type or "",
            yesno(student.pwd_id),
            yesno(student.fourps),
            student.fourps_no or "",
            yesno(student.indigenous),
            student.indigenous_name or "",
            grade_label(admission.elem_grade_level, elem_map),
            grade_label(admission.jhs_grade_level, jhs_map),
            grade_label(admission.shs_grade_level, shs_map),
            admission.reason_not_attending or "",
            admission.reason_not_attending_others or "",
            yesno(admission.als_program_attended),
            admission.als_programtype_attended or "",
            yesno(admission.als_program_completed),
            admission.als_program_reason_uncompleted or "",
            distance_map.get(admission.distance_home_school, ""),
            travel_map.get(admission.travel_time, ""),
            admission.transportation_type or "",
            admission.days_available or "",
            yesno(admission.mon_available),
            yesno(admission.tue_available),
            yesno(admission.wed_available),
            yesno(admission.thu_available),
            yesno(admission.fri_available),
            yesno(admission.sat_available),
            yesno(admission.sun_available),
            yesno(admission.mode_blended),
            yesno(admission.mode_online),
            yesno(admission.mode_homeschooling),
            yesno(admission.mode_modular_print),
            yesno(admission.mode_modular_digital),
            yesno(admission.mode_rbt),
            yesno(admission.mode_tv),
            admission.prev_learning_center_id.lc_name if admission.prev_learning_center_id else "",
            yesno(admission.transfer),
            admission.transfer_history or "",
            type_school_map.get(admission.type_school_attended, ""),
            yesno(admission.internet_access),
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="student_admissions.xlsx"'
    wb.save(response)
    return response
