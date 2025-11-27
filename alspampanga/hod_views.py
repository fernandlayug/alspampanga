from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from app.models import ProgramType, ProgramCategory, Sector, Program, School_Year, Livelihood, CustomUser, Student, Teacher, District, Learning_Center, Municipality, Admission, Region, Province, Barangay, LivelihoodCategory, LivelihoodProgram
from django.contrib import messages
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.db.models import Count, Q  # Import Q
from io import BytesIO
from django.http import HttpResponseBadRequest
from django.http import HttpResponse
from django.db.models import OuterRef, Subquery
import xlsxwriter # type: ignore
from django.db.models import F, Count, Q, Sum
from django.db.models.functions import TruncMonth, ExtractYear
import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment

#for login required
@login_required(login_url='/')

def HOME(request):
    # --- School Year Filter ---
    school_years = School_Year.objects.all().order_by("-sy_start")
    selected_school_year_id = request.GET.get("school_year")

    if selected_school_year_id and selected_school_year_id != "all":
        try:
            selected_school_year = School_Year.objects.get(id=selected_school_year_id)
            admissions = Admission.objects.filter(sy_id=selected_school_year)
        except School_Year.DoesNotExist:
            admissions = Admission.objects.none()
            selected_school_year = None
    else:
        admissions = Admission.objects.all()
        selected_school_year = None

    # --- Student Counts ---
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

    # --- Students per Learning Center ---
    students_per_center = (
        admissions.values("learning_center_id__lc_name")
        .annotate(
            total_students=Count("id"),
            male_students=Count("id", filter=Q(student_id__student__gender="Male")),
            female_students=Count("id", filter=Q(student_id__student__gender="Female")),
        )
        .order_by("learning_center_id__lc_name")
    )

    # --- Students per District ---
    students_per_district = (
        admissions
        .annotate(
            district_name=F('learning_center_id__district_id__districtname'),
            student_gender=F('student_id__student__gender')
        )
        .values('district_name')
        .annotate(
            total_students=Count('id'),
            male_students=Count('id', filter=Q(student_id__student__gender='Male')),
            female_students=Count('id', filter=Q(student_id__student__gender='Female'))
        )
        .order_by('district_name')
    )

    # --- Livelihood Filters (by date) ---
    selected_begin_date = request.GET.get("begin_date")
    selected_end_date = request.GET.get("end_date")

    # ALS-EST (Education and Skills) Program
    try:
        als_est_category = LivelihoodCategory.objects.get(
            livelihoodcategory_name="ALS-EST (Education and Skills) Program"
        )
        als_est_programs = Livelihood.objects.filter(
            livelihoodcategory_id=als_est_category
        )

        if selected_begin_date:
            als_est_programs = als_est_programs.filter(program_start__gte=selected_begin_date)
        if selected_end_date:
            als_est_programs = als_est_programs.filter(program_start__lte=selected_end_date)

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

    # ALS Literacy Cum Livelihood Program
    try:
        als_lcl_category = LivelihoodCategory.objects.get(
            livelihoodcategory_name="ALS Literacy Cum Livelihood Program"
        )
        als_lcl_programs = Livelihood.objects.filter(
            livelihoodcategory_id=als_lcl_category
        )

        if selected_begin_date:
            als_lcl_programs = als_lcl_programs.filter(program_start__gte=selected_begin_date)
        if selected_end_date:
            als_lcl_programs = als_lcl_programs.filter(program_start__lte=selected_end_date)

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

    # --- Context for Template ---
    context = {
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
        'students_per_district': list(students_per_district),

        'selected_begin_date': selected_begin_date,
        'selected_end_date': selected_end_date,

        'als_est_participants': list(als_est_participants),
        'als_lcl_participants': list(als_lcl_participants),

        'admissions': admissions,
    }

    return render(request, "hod/home.html", context)

@login_required(login_url='/')
def ADD_STUDENT(request):
    # program = Program.objects.all()
    # school_year = School_Year.objects.all()
    region = Region.objects.all()
    
    if request.method == "POST":
        profile_pic = request.FILES.get('profile_pic')
        first_name = request.POST.get('first_name').upper()
        last_name = request.POST.get('last_name').upper()
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        gender = request.POST.get('gender')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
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
                user_type = 3,
            )        
            user.set_password(password)
            user.save()
            
            # program = Program.objects.get(id = program_id)
            # school_year = School_Year.objects.get(id = school_year_id)
            
            student = Student(
                
                admin = user, 
                gender = gender,
                region_id_id = region_id,
                province_id_id = province_id,
                municipality_id_id = municipality_id,
                barangay_id_id = barangay_id,
                mobile_no = mobile
            )
            
            student.save()
            messages.success(request,user.first_name + " " + user.last_name + " is successfully added")
            return redirect('add_student')
          
    context = {
        # 'program':program,
        # 'school_year':school_year,
        'region':region
    }
    
    return render(request, 'hod/add_student.html', context)

def VIEW_STUDENT(request):
    
    municipality_id = request.GET.get('municipality_id')
   
    
    municipalities = Municipality.objects.filter(province_id__province_name='Pampanga')
    
    students = Student.objects.filter(province_id__province_name='Pampanga')
    
    if municipality_id:
        students = Student.objects.filter(municipality_id=municipality_id)
          
    latest_admission = Admission.objects.filter(
        student_id=OuterRef('admin')
    )
    
    students = students.annotate(
        admission_status=Subquery(latest_admission.values('admission_status')[:1])
    )        
        
    context = {
        'student':students,
        'municipalities':municipalities
    }
    print(students)
    return render(request, 'hod/view_student.html', context)

@login_required(login_url='/')
def VIEWALL_STUDENT(request):
    
        municipality_id = request.GET.get('municipality')
    
        municipalities = Municipality.objects.all()
    
        if municipality_id:
            admission = Admission.objects.filter(municipality_id=municipality_id)
        else:
            admission = Admission.objects.all()
        
        context = {

            'admission': admission,
            'municipalities':municipalities
         }

        return render(request, 'hod/view_studentall.html', context)


def DELETE_STUDENT(request, admin):
    student = CustomUser.objects.get(id = admin)
    student.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_student')

def ADD_PROGRAM(request):
    program = Program.objects.all()

    if request.method == "POST":
        program_name = request.POST.get('programtype_name')
        programcategory_id = request.POST.get('programcategory_id')
        program_id = request.POST.get('program_id')
        
        # print(program_name)
        program = ProgramType (
            programtype_name = program_name,
            programcategory_id_id = programcategory_id,
            program_id_id = program_id
        )
        program.save()
        

        messages.success(request, 'Program successfully added!')
        return redirect('add_program')
    
    context = {
        'program':program
    }
    return render(request, 'hod/add_program.html', context)


def VIEW_PROGRAM(request):
    programtype = ProgramType.objects.all()
    # print(program)
    context = {
        'programtype':programtype,
    }
    return render(request, 'hod/view_program.html', context)

def EDIT_PROGRAM(request, id):
    program = Program.objects.all()
    programtype = ProgramType.objects.get(id = id)
    programcategory = ProgramCategory.objects.filter(id=programtype.programcategory_id_id)


    context = {
        'programtype':programtype,
        'program':program,
        'programcategory':programcategory
    }
    
    return render(request, 'hod/edit_program.html', context)

def UPDATE_PROGRAM(request):
    if request.method == "POST":
        programtype_id = request.POST.get('programtype_id')
        program_id = request.POST.get('program_id')
        programcategory_id = request.POST.get('programcategory_id')
        programtype_name = request.POST.get('program_name')
        
        program = ProgramType.objects.get(id=programtype_id)
        program.programtype_name = programtype_name
        program.programcategory_id_id = programcategory_id
        program.program_id_id = program_id
        program.save()
        
        messages.success(request, "Program successfully upated")
        return redirect('view_program')
    
    return render(request, 'hod/edit_program.html')

def DELETE_PROGRAM(request, id):
    program = Program.objects.get(id = id)
    program.delete()
    messages.success(request, 'Program successfully deleted')
    return redirect('view_program')

@login_required(login_url='/')
def ADD_TEACHER(request):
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
        district_id = request.POST.get('district_id')
        province_id = request.POST.get('province_id')
        region_id = request.POST.get('region_id')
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
                municipality_id_id = municipality_id,
                barangay_id_id = barangay_id,
                province_id_id = province_id,
                region_id_id = region_id,
                district_id_id = district_id
                
                
                
            )
            teacher.save()
            messages.success(request,user.first_name + " " + user.last_name + " is successfully added")
            return redirect('add_teacher')
        
    context = {
        'region':region,
        'province':province
    }
    return render(request,'hod/add_teacher.html',context)

def EDIT_TEACHER(request, id):
    region = Region.objects.all()
  
    
    try:
        teacher = Teacher.objects.get(id = id)
    except Teacher.DoesNotExist:
        return redirect('some-error-page')
    
    selected_municipality_id = teacher.municipality_id_id
    selected_barangay_id = teacher.barangay_id_id
  
    district = District.objects.filter(municipality_id=selected_municipality_id)
   
    
    
    context = {
        'teacher':teacher,
        'region':region,
        'selected_municipality_id': selected_municipality_id,
        'selected_barangay_id': selected_barangay_id,
        'district':district
    }
    
    return render(request,'hod/edit_teacher.html', context)

def VIEW_TEACHER(request):
    municipality_id = request.GET.get('municipality')
    
    municipalities = Municipality.objects.filter(province_id__province_name='Pampanga')
    
    if municipality_id:
        teacher = Teacher.objects.filter(municipality_id=municipality_id)
    else:    
        teacher = Teacher.objects.all()
    
    context = {
        'teacher':teacher,
        'municipalities':municipalities
    }
    print(teacher)
    return render(request, 'hod/view_teacher.html', context)


def UPDATE_TEACHER(request):
    if request.method == "POST":
        teacher_id  = request.POST.get('teacher_id')
        profile_pic = request.FILES.get("profile_pic")
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        gender = request.POST.get('gender')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        district_id = request.POST.get('district_id')
        mobile  = request.POST.get('mobile')

        user = CustomUser.objects.get(id=teacher_id)
               
        user.first_name = first_name
        user.last_name = last_name
        user.username = username
        user.email = email

        if password !=None and password != "":
            user.set_password(password)
                    
        if profile_pic !=None and profile_pic != "":
            user.profile_pic = profile_pic
        user.save()
                       
        teacher = Teacher.objects.get(admin = teacher_id)
        teacher.gender = gender
        teacher.municipality_id_id = municipality_id
        teacher.barangay_id_id = barangay_id
        teacher.district_id_id = district_id
        teacher.mobile = mobile
        teacher.save()
  
        messages.success(request,'Record are successfully updated')
        return redirect('view_teacher')
    return render(request,'hod/edit_teacher.html')

def DELETE_TEACHER(request, admin):
    teacher = CustomUser.objects.get(id = admin)
    teacher.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_teacher')
    
# def ADD_SCHOOLYEAR(request):
#     if request.method == "POST":
#         sy_start = request.POST.get('sy_start')
#         sy_end = request.POST.get('sy_end')
#         # print(program_name)
#         school_year = School_Year (
#             sy_start = sy_start,
#             sy_end = sy_end,
#         )
#         school_year.save()
#         messages.success(request, 'School Year successfully added!')
#         return redirect('add_schoolyear')
#     return render(request, 'hod/add_schoolyear.html')

def ADD_SCHOOLYEAR(request):
    if request.method == "POST":
        sy_start = request.POST.get('sy_start')
        sy_end = request.POST.get('sy_end')

        # Extract year only from sy_start
        from datetime import datetime
        sy_start_year = datetime.strptime(sy_start, "%Y-%m-%d").year

        # Check if that year already exists in the DB
        if School_Year.objects.filter(sy_start__year=sy_start_year).exists():
            messages.error(request, f"School Year {sy_start_year} already exists!")
            return redirect('add_schoolyear')

        # If not exists, save it
        school_year = School_Year(
            sy_start=sy_start,
            sy_end=sy_end,
        )
        school_year.save()
        messages.success(request, 'School Year successfully added!')
        return redirect('add_schoolyear')

    return render(request, 'hod/add_schoolyear.html')


def VIEW_SCHOOLYEAR(request):
    schoolyear = School_Year.objects.all()
    
    context = {
        'schoolyear':schoolyear,
    }
    # print(teacher)
    return render(request, 'hod/view_schoolyear.html', context)


def EDIT_SCHOOLYEAR(request, id):
    schoolyear = School_Year.objects.filter(id = id)
    
    context = {
        'schoolyear':schoolyear
    }
    
    return render(request,'hod/edit_schoolyear.html', context)


def UPDATE_SCHOOLYEAR(request):
    if request.method == "POST":
        id = request.POST.get('id')
        sy_start = request.POST.get('sy_start')
        sy_end = request.POST.get('sy_end')
        # print(program)
        
        schoolyear = School_Year.objects.get(id = id)
        schoolyear.sy_start = sy_start
        schoolyear.sy_end = sy_end
        
        schoolyear.save()
        
        messages.success(request, "School Year successfully upated")
        return redirect('view_schoolyear')
    return render(request, 'hod/edit_schoolyear.html')

def DELETE_SCHOOLYEAR(request, id):
    schoolyear = School_Year.objects.get(id = id)
    schoolyear.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_schoolyear')


def ADD_LEARNINGCENTER(request):
    region = Region.objects.all()
    municipality = Municipality.objects.all()
    district = District.objects.all()
    teacher = Teacher.objects.all()
       
    if request.method == "POST":
        clc_no = request.POST.get('clc_no')
        clc_type = request.POST.get('clc_type')
        lc_name = request.POST.get('lc_name')
        lc_location = request.POST.get('lc_location')
        district_id = request.POST.get('district_id')
        faculty_id = request.POST.get('teacher_id')
        municipality_id = request.POST.get('municipality_id')
        barangay_id = request.POST.get('barangay_id')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        sector_id = request.POST.get('sector_id')
             
        district = District.objects.get(id = district_id)
            
        learningcenter = Learning_Center(
                clc_no = clc_no,
                clc_type = clc_type,
                lc_name = lc_name, 
                lc_location = lc_location,
                district_id_id= district_id,
                faculty_id_id=faculty_id,
                municipality_id_id= municipality_id,
                barangay_id_id = barangay_id,
                province_id_id = province_id,
                region_id_id = region_id,
                sector_id_id = sector_id
                 
            )            
        learningcenter.save()
        messages.success(request, learningcenter.lc_name + " is successfully added")
        return redirect('add_learningcenter')
    
    context = {
        'district': district,
        'region':region,
        'municipality':municipality,
        'teacher':teacher
    }
    
    return render(request, 'hod/add_learningcenter.html', context)

def VIEW_LEARNINGCENTER(request):
    sector_id = request.GET.get('sector')
    
    # municipalities = Municipality.objects.filter(province_id__province_name='Pampanga')
    sectors = Sector.objects.all()
    
    if sector_id:
        learningcenter = Learning_Center.objects.filter(sector_id=sector_id)
    else:    
        learningcenter = Learning_Center.objects.all()
    
    
    context = {
        'learningcenter':learningcenter,
        'sectors':sectors
    }
    # print(teacher)
    return render(request, 'hod/view_learningcenter.html', context)


def DELETE_LEARNINGCENTER(request, id):
    learningcenter = Learning_Center.objects.get(id = id)
    learningcenter.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_learningcenter')


def EDIT_LEARNINGCENTER(request, id):
    region = Region.objects.all()

    try:
        learningcenter = Learning_Center.objects.get(id = id)
    except Learning_Center.DoesNotExist:
        return redirect('some-error-page')
    
    
    selected_municipality_id = learningcenter.municipality_id_id
    selected_barangay_id = learningcenter.barangay_id_id
    selected_district_id = learningcenter.district_id_id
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
    
    return render(request,'hod/edit_learningcenter.html', context)

def UPDATE_LEARNINGCENTER(request):
    if request.method == "POST":
        learningcenter_id = request.POST.get('learningcenter_id')
        lc_name = request.POST.get('lc_name')
        lc_location = request.POST.get('lc_location')
        district_id = request.POST.get('district_id')
        municipality_id = request.POST.get('municipality_id')
        teacher_id = request.POST.get('teacher_id')
        clc_no = request.POST.get('clc_no')
        clc_type = request.POST.get('clc_type')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        barangay_id = request.POST.get('barangay_id')
        sector_id = request.POST.get('sector_id')
        
        
        learningcenter = Learning_Center.objects.get(id = learningcenter_id)
        learningcenter.clc_no = clc_no
        learningcenter.clc_type = clc_type
        learningcenter.lc_name = lc_name
        learningcenter.lc_location = lc_location
        learningcenter.district_id_id = district_id
        learningcenter.municipality_id_id = municipality_id
        learningcenter.barangay_id_id = barangay_id
        learningcenter.province_id_id = province_id
        learningcenter.region_id_id = region_id
        learningcenter.faculty_id_id = teacher_id
        learningcenter.sector_id_id = sector_id
        
        learningcenter.save()
        messages.success(request, 'Learning Center successfully updated')
        return redirect('view_learningcenter')
    return render(request, 'hod/edit_learningcenter.html')

@login_required(login_url='/')
def search_students(request):
    query = request.GET.get('query', '')
    if query:
        students = Student.objects.filter(
            Q(admin__first_name__icontains=query) |
            Q(admin__last_name__icontains=query) |
            Q(admin__email__icontains=query) |
            Q(mobile_no__icontains=query)
        )
    else:
        students = Student.objects.all()
        
    context = {'student': students}
    html = render_to_string('hod/includes/student_list.html', context)
    return JsonResponse({'html': html})

@login_required(login_url='/')
def search_teachers(request):
    query = request.GET.get('query', '')
    if query:
        teachers = Teacher.objects.filter(
            Q(admin__first_name__icontains=query) |
            Q(admin__last_name__icontains=query) |
            Q(admin__email__icontains=query) |
            Q(mobile__icontains=query)
        )
    else:
        teachers = Teacher.objects.all()
        
    context = {'teacher': teachers}
    html = render_to_string('hod/includes/teacher_list.html', context)
    return JsonResponse({'html': html})


@login_required(login_url='/')
def search_learningcenter(request):
    query = request.GET.get('query', '')
    if query:
        learningcenters = Learning_Center.objects.filter(
            Q(lc_name__icontains=query) |
            Q(lc_location__icontains=query) |
            Q(faculty_id__first_name__icontains=query) |
            Q(faculty_id__last_name__icontains=query) |
            Q(faculty_id__email__icontains=query)
        )
    else:
        learningcenters = Learning_Center.objects.all()
        
    context = {'learningcenter': learningcenters}
    html = render_to_string('hod/includes/learningcenter_list.html', context)
    return JsonResponse({'html': html})



@login_required(login_url='/')
def DOWNLOADSTUDENTS(request):
    # Get the municipality ID from the request
    municipality_id = request.GET.get('municipality_id')

     # Retrieve students based on the selected municipality, or get all students if no municipality is selected
    if municipality_id:
        students = Student.objects.filter(municipality_id=municipality_id)
    else:
        students = Student.objects.all()

    # Create a BytesIO buffer to hold the Excel file
    output = BytesIO()
    
    # Create a new Excel workbook and add a worksheet
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    # Define the header row
    headers = ['ID', 'Name', 'Gender', 'Email', 'Mobile No', 'Municipality']
    
    # Write header row
    for col_num, header in enumerate(headers):
        worksheet.write(0, col_num, header)

    # Write data rows
    for row, student in enumerate(students, start=1):
        user = student.admin  # Get the associated CustomUser object
        email = user.email if user else "N/A"
        
        worksheet.write(row, 0, student.id)
        worksheet.write(row, 1, f"{user.last_name}, {user.first_name} " if user else "N/A")
        worksheet.write(row, 2, student.gender)
        worksheet.write(row, 3, email)
        worksheet.write(row, 4, student.mobile_no)
        worksheet.write(row, 5, student.municipality_id.municipality_name)


    # Close the workbook to finalize it
    workbook.close()
    
    # Rewind the buffer to the beginning so it can be read from
    output.seek(0)

    # Create the response with the Excel file
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=students_list.xlsx'

    return response


@login_required(login_url='/')
def DOWNLOADTEACHERS(request):
    # Get the municipality ID from the request
    municipality_id = request.GET.get('municipality_id')

     # Retrieve students based on the selected municipality, or get all students if no municipality is selected
    if municipality_id:
        teachers = Teacher.objects.filter(municipality_id=municipality_id)
    else:
        teachers = Teacher.objects.all()

    # Create a BytesIO buffer to hold the Excel file
    output = BytesIO()
    
    # Create a new Excel workbook and add a worksheet
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    # Define the header row
    headers = ['ID', 'Name', 'Gender', 'Email', 'Mobile No', 'Municipality']
    
    # Write header row
    for col_num, header in enumerate(headers):
        worksheet.write(0, col_num, header)

    # Write data rows
    for row, teacher in enumerate(teachers, start=1):
        user = teacher.admin  # Get the associated CustomUser object
        email = user.email if user else "N/A"
        
        worksheet.write(row, 0, teacher.id)
        worksheet.write(row, 1, f"{user.last_name}, {user.first_name}" if user else "N/A")
        worksheet.write(row, 2, teacher.gender)
        worksheet.write(row, 3, email)
        worksheet.write(row, 4, teacher.mobile)
        worksheet.write(row, 5, teacher.municipality_id.municipality_name)


    # Close the workbook to finalize it
    workbook.close()
    
    # Rewind the buffer to the beginning so it can be read from
    output.seek(0)

    # Create the response with the Excel file
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=teachers_list.xlsx'

    return response


@login_required(login_url='/')
def DOWNLOADLEARNINGCENTERS(request):
    # Get the municipality ID from the request
    sector_id = request.GET.get('sector_id')

     # Retrieve students based on the selected municipality, or get all students if no municipality is selected
    if sector_id:
        learningcenters = Learning_Center.objects.filter(sector_id=sector_id)
    else:
        learningcenters = Learning_Center.objects.all()

    # Create a BytesIO buffer to hold the Excel file
    output = BytesIO()
    
    # Create a new Excel workbook and add a worksheet
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    # Define the header row
    headers = ['ID', 'Learning Center', 'Barangay', 'District', 'Municipality', 'Assigned Teacher']
    
    # Write header row
    for col_num, header in enumerate(headers):
        worksheet.write(0, col_num, header)

    # Write data rows
    for row, learningcenter in enumerate(learningcenters, start=1):

          
        worksheet.write(row, 0, learningcenter.id)
        worksheet.write(row, 1, learningcenter.lc_name)
        worksheet.write(row, 2, learningcenter.lc_location)
        worksheet.write(row, 3, learningcenter.district_id.districtname)
        worksheet.write(row, 4, learningcenter.municipality_id.municipality_name)
        worksheet.write(row, 5, f"{learningcenter.faculty_id.last_name}, {learningcenter.faculty_id.first_name}" if learningcenter.faculty_id else "N/A")


    # Close the workbook to finalize it
    workbook.close()
    
    # Rewind the buffer to the beginning so it can be read from
    output.seek(0)

    # Create the response with the Excel file
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=learningcenter_list.xlsx'

    return response

def STUDENTDETAILS(request,id):
    student = Student.objects.filter(id = id)
    municipality = Municipality.objects.all()
    
    
    context = {
        'student':student,
        'municipality':municipality
   
    }
    return render(request, 'hod/student_details.html', context)

def TEACHERDETAILS(request,id):
    teacher = Teacher.objects.filter(id = id)
    municipality = Municipality.objects.all()
    
    
    context = {
        'teacher':teacher,
        'municipality':municipality
   
    }
    return render(request, 'hod/teacher_details.html', context)

def ADD_DISTRICT(request):
    region = Region.objects.all()
    sector = Sector.objects.all()
       
    if request.method == "POST":
        districtname = request.POST.get('districtname')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        municipality_id = request.POST.get('municipality_id')
        sector_id= request.POST.get('sector_id')
             
            
        district = District(
                districtname = districtname,
                region_id_id = region_id,
                province_id_id = province_id, 
                municipality_id_id= municipality_id,
                sector_id_id=sector_id
                              
            )            
        district.save()
        messages.success(request, district.districtname + " is successfully added")
        return redirect('add_district')
    
    context = {
        'region':region,
        'sector':sector
    }
    
    return render(request, 'hod/add_district.html', context)

def VIEW_DISTRICT(request):
  
    sector_id = request.GET.get('sector')
    if sector_id:
        district = District.objects.filter(sector_id=sector_id)
    else:
        district = District.objects.all()
        
    sector = Sector.objects.all()
    
    context = {
        'district':district,
        'sector':sector
    }
    return render(request, 'hod/view_district.html', context)

def EDIT_DISTRICT(request, id):
    region = Region.objects.all()
    sector = Sector.objects.all()
    try:
        district = District.objects.get(id=id)
    except District.DoesNotExist:
        # Handle the case when the district does not exist
        return redirect('some-error-page')  # Redirect or show an error message

    # barangay = Barangay.objects.filter(id=id)
    
    selected_municipality_id = district.municipality_id_id

    
    context = {
        'district': district,
        'region': region,
        'sector':sector,
        'selected_municipality_id': selected_municipality_id,
      
    }
    
    return render(request, 'hod/edit_district.html', context)

def UPDATE_DISTRICT(request):
    if request.method == "POST":
        district_id = request.POST.get('district_id')
        districtname = request.POST.get('districtname')
        region_id = request.POST.get('region_id')
        province_id = request.POST.get('province_id')
        municipality_id = request.POST.get('municipality_id')
       
        sector_id = request.POST.get('sector_id')
        
        district = District.objects.get(id = district_id)
        district.districtname = districtname
        district.region_id_id = region_id
        district.province_id_id = province_id
        district.municipality_id_id = municipality_id

        district.sector_id_id = sector_id
        
        district.save()
        messages.success(request, 'District successfully updated')
        return redirect('view_district')
    return render(request, 'hod/edit_district.html')

def DELETE_DISTRICT(request, id):
    district = District.objects.get(id = id)
    district.delete()
    messages.success(request, 'Records successfully deleted')
    return redirect('view_district')

@login_required(login_url='/')
def search_district(request):
    query = request.GET.get('query', '')
    if query:
        districts = District.objects.filter(
            Q(districtname__icontains=query)
        )
    else:
        districts = District.objects.all()
        
    context = {'district': districts}
    html = render_to_string('hod/includes/district_list.html', context)
    return JsonResponse({'html': html})


@login_required(login_url='/')
def DOWNLOADDISTRICT(request):
    # Get the municipality ID from the request
    sector_id = request.GET.get('sector')

     # Retrieve students based on the selected municipality, or get all students if no municipality is selected
    if sector_id:
        district = District.objects.filter(sector_id=sector_id)
    else:
        district = District.objects.all()

    # Create a BytesIO buffer to hold the Excel file
    output = BytesIO()
    
    # Create a new Excel workbook and add a worksheet
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    # Define the header row
    headers = ['ID', 'District', 'Municipality', 'Barangay', 'Sector']
    
    # Write header row
    for col_num, header in enumerate(headers):
        worksheet.write(0, col_num, header)

    # Write data rows
    for row, district in enumerate(district, start=1):

          
        worksheet.write(row, 0, district.id)
        worksheet.write(row, 1, district.districtname)
        worksheet.write(row, 2, district.municipality_id.municipality_name)
        worksheet.write(row, 3, district.barangay_id.barangay_name)
        worksheet.write(row, 4, district.sector_id.sectorname)
     
    # Close the workbook to finalize it
    workbook.close()
    
    # Rewind the buffer to the beginning so it can be read from
    output.seek(0)

    # Create the response with the Excel file
    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=district_list.xlsx'

    return response

def VIEW_ALLLIVELIHOODPROGRAM(request):
    # Load all livelihood records, with related category and program
    livelihood = (
        Livelihood.objects
        .select_related("livelihoodcategory_id", "livelihoodprogram_id", "district_id")
        .all()
    )

    # Compute total participants per row (for display)
    for participant in livelihood:
        participant.total_participants = (participant.participant_male or 0) + (participant.participant_female or 0)

    # Filter dropdown data
    districts = District.objects.all().order_by("districtname")
    categories = LivelihoodCategory.objects.all().order_by("livelihoodcategory_name")

    # Totals
    total_male = sum((p.participant_male or 0) for p in livelihood)
    total_female = sum((p.participant_female or 0) for p in livelihood)
    total_all = total_male + total_female

    context = {
        "livelihood": livelihood,
        "districts": districts,
        "categories": categories,
        "total_male": total_male,
        "total_female": total_female,
        "total_all": total_all,
    }
    return render(request, "hod/view_livelihood.html", context)

@login_required(login_url='/')
def search_hod_livelihoodprogram(request):
    query = request.GET.get('query', '').strip()
    district = request.GET.get('district', '').strip()
    category = request.GET.get('category', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    # Start with all records, join related tables for efficiency
    livelihood = (
        Livelihood.objects
        .select_related("livelihoodcategory_id", "livelihoodprogram_id", "district_id")
        .all()
    )

    # Apply filters
    if query:
        livelihood = livelihood.filter(
            Q(livelihoodprogram_id__program_name__icontains=query) |   # ✅ was livelihood_name
            Q(livelihoodcategory_id__livelihoodcategory_name__icontains=query) |
            Q(sponsor__icontains=query)
        )

    if district:
        livelihood = livelihood.filter(district_id=district)

    if category:
        livelihood = livelihood.filter(livelihoodcategory_id=category)

    if start_date:
        livelihood = livelihood.filter(program_start__gte=start_date)

    if end_date:
        livelihood = livelihood.filter(program_end__lte=end_date)

    # Calculate total participants per row
    for participant in livelihood:
        participant.total_participants = (
            (participant.participant_male or 0) +
            (participant.participant_female or 0)
        )

    # Totals for footer row
    total_male = sum((p.participant_male or 0) for p in livelihood)
    total_female = sum((p.participant_female or 0) for p in livelihood)
    total_all = total_male + total_female

    context = {
        "livelihood": livelihood,
        "total_male": total_male,
        "total_female": total_female,
        "total_all": total_all,
    }

    html = render_to_string(
        "hod/includes/livelihood_list.html",
        context,
        request=request,   # 👈 good practice when rendering partials for AJAX
    )
    return JsonResponse({"html": html})



@login_required(login_url='/')
def HOD_DOWNLOADLIVELIHOOD_ALL(request):
  

      # Get filter parameters from GET request
    query = request.GET.get('query', '')
    district = request.GET.get('district', '')
    category = request.GET.get('category', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    # Apply filters
    livelihood = Livelihood.objects.all()

    if query:
        livelihood = livelihood.filter(Q(livelihood_name__icontains=query))
    if district:
        livelihood = livelihood.filter(district_id=district)
    if category:
        livelihood = livelihood.filter(livelihoodcategory_id=category)
    if start_date:
        livelihood = livelihood.filter(program_start__gte=start_date)
    if end_date:
        livelihood = livelihood.filter(program_end__lte=end_date)

    # Create Excel file in memory
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet()

    headers = ['Category', 'Program Name', 'Benefactor', 'Venue', 'Province', 'Municipality', 'Barangay',
               'Date Start', 'Date End', 'Male Participant', 'Female Participant', 'Total', 'Link']

    for col, header in enumerate(headers):
        worksheet.write(0, col, header)

    col_widths = [len(header) for header in headers]

    for row, item in enumerate(livelihood, start=1):
        category_name = item.livelihoodcategory_id.livelihoodcategory_name if item.livelihoodcategory_id else "N/A"
        livelihood_name = item.livelihood_name or "N/A"
        benefactor = item.sponsor or "N/A"
        venue = item.venue or "N/A"
        province = item.province_id.province_name if item.province_id else "N/A"
        municipality = item.municipality_id.municipality_name if item.municipality_id else "N/A"
        barangay = item.barangay_id.barangay_name if item.barangay_id else "N/A"
        program_start = item.program_start.strftime('%m/%d/%Y') if item.program_start else "N/A"
        program_end = item.program_end.strftime('%m/%d/%Y') if item.program_end else "N/A"
        participant_male = item.participant_male or 0
        participant_female = item.participant_female or 0
        total_participants = participant_male + participant_female
        storage_link = item.storage_link or "N/A"

        row_data = [category_name, livelihood_name, benefactor, venue, province, municipality, barangay,
                    program_start, program_end, participant_male, participant_female, total_participants, storage_link]

        for col, data in enumerate(row_data):
            worksheet.write(row, col, data)
            col_widths[col] = max(col_widths[col], len(str(data)))

    for col, width in enumerate(col_widths):
        worksheet.set_column(col, col, width + 2)

    workbook.close()
    output.seek(0)

    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=filtered_livelihood.xlsx'
    return response



def VIEW_STUDENTADMISSION_ADMIN(request):
    if request.method == "GET":
        sy_id = request.GET.get('sy_id')
        learning_center_id = request.GET.get('learning_center')
        programtype_id = request.GET.get('programtype')
        status = request.GET.get('status')
        teacher_id = request.GET.get('teacher')  # NEW filter

        if not sy_id:
            return HttpResponseBadRequest("Missing 'sy_id' parameter")

        try:
            sy_id = int(sy_id)
        except ValueError:
            return HttpResponseBadRequest("'sy_id' must be an integer")

        # ✅ Base query
        admission = Admission.objects.filter(sy_id_id=sy_id)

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

        if teacher_id:
            try:
                teacher_id = int(teacher_id)
                admission = admission.filter(learning_center_id__faculty_id=teacher_id)  # ✅ join filter
            except ValueError:
                return HttpResponseBadRequest("'teacher' must be an integer")

        school_year = School_Year.objects.all()
        learning_centers = Learning_Center.objects.all()
        programtypes = ProgramType.objects.all()
        teachers = CustomUser.objects.filter(user_type="2")  # ✅ all teachers
        statuses = ["Potential","Registered", "Enrolled in LIS", "Completer","Non-Completer","AE Registrants","AE Takers","Passer","Non-Passer"]

        context = {
            "school_year": school_year,
            "admission": admission,
            "sy_id": sy_id,
            "learning_centers": learning_centers,
            "programtypes": programtypes,
            "teachers": teachers,  # ✅ send to template
            "statuses": statuses,
            "selected_learning_center": learning_center_id,
            "selected_programtype": programtype_id,
            "selected_status": status,
            "selected_teacher": teacher_id,  # ✅ keep selected
        }

        return render(request, "hod/view_studentSY.html", context)

    return HttpResponseBadRequest("Invalid request method")

# def TEACHER_STUDENT_SUMMARY(request):
#     # --- Get selected filters safely ---
#     selected_school_year_id = request.GET.get("school_year", "all")
#     selected_district_id = request.GET.get("district", "all")

#     # --- Load dropdown data ---
#     school_years = School_Year.objects.all().order_by("-sy_start")
#     districts = District.objects.all().order_by("districtname")

#     # --- Base queryset ---
#     admissions = Admission.objects.all()

#     # --- Apply School Year Filter ---
#     if selected_school_year_id != "all":
#         admissions = admissions.filter(sy_id_id=selected_school_year_id)

#     # --- Apply District Filter ---
#     if selected_district_id != "all":
#         admissions = admissions.filter(
#             learning_center_id__faculty_id__teacher__district_id=selected_district_id
#         )

#     # --- Aggregate Faculty Summary ---
#     faculty_summary = (
#         admissions.values(
#             "learning_center_id__faculty_id__first_name",
#             "learning_center_id__faculty_id__last_name",
#             "learning_center_id__faculty_id__profile_pic",
#             "learning_center_id__faculty_id__teacher__district_id__districtname",
#         )
#         .annotate(
#             total_students=Count("id"),
#             male_students=Count("id", filter=Q(student_id__student__gender="Male")),
#             female_students=Count("id", filter=Q(student_id__student__gender="Female")),
#             potential=Count("id", filter=Q(admission_status="Potential")),
#             registered=Count("id", filter=Q(admission_status="Registered")),
#             enrolled_in_lis=Count("id", filter=Q(admission_status="Enrolled in LIS")),
#             completer=Count("id", filter=Q(admission_status="Completer")),
#             noncompleter=Count("id", filter=Q(admission_status="Non-Completer")),
#             aeregistrants=Count("id", filter=Q(admission_status="AE Registrants")),
#             aetakers=Count("id", filter=Q(admission_status="AE Takers")),
#             passer=Count("id", filter=Q(admission_status="Passer")),
#             nonpasser=Count("id", filter=Q(admission_status="Non-Passer")),
#         )
#         .order_by("learning_center_id__faculty_id__last_name")
#     )

#     # --- Compute Grand Totals ---
#     total_students = sum(f["total_students"] for f in faculty_summary)
#     total_male = sum(f["male_students"] for f in faculty_summary)
#     total_female = sum(f["female_students"] for f in faculty_summary)

#     total_potential = sum(f["potential"] for f in faculty_summary)
#     total_registered = sum(f["registered"] for f in faculty_summary)
#     total_enrolled_in_lis = sum(f["enrolled_in_lis"] for f in faculty_summary)
#     total_completer = sum(f["completer"] for f in faculty_summary)
#     total_noncompleter = sum(f["noncompleter"] for f in faculty_summary)
#     total_aeregistrants = sum(f["aeregistrants"] for f in faculty_summary)
#     total_aetakers = sum(f["aetakers"] for f in faculty_summary)
#     total_passer = sum(f["passer"] for f in faculty_summary)
#     total_nonpasser = sum(f["nonpasser"] for f in faculty_summary)

#     # --- Prepare context for template ---
#     context = {
#         "school_years": school_years,
#         "districts": districts,
#         "selected_school_year_id": selected_school_year_id,
#         "selected_district_id": selected_district_id,
#         "faculty_summary": faculty_summary,
#         # ✅ Totals for footer
#         "total_students": total_students,
#         "total_male": total_male,
#         "total_female": total_female,
#         "total_potential": total_potential,
#         "total_registered": total_registered,
#         "total_enrolled_in_lis": total_enrolled_in_lis,
#         "total_completer": total_completer,
#         "total_noncompleter": total_noncompleter,
#         "total_aeregistrants": total_aeregistrants,
#         "total_aetakers": total_aetakers,
#         "total_passer": total_passer,
#         "total_nonpasser": total_nonpasser,
#     }

#     return render(request, "hod/teacher_student_summary.html", context)

def TEACHER_STUDENT_SUMMARY(request):
    # --- Get selected filters safely ---
    selected_school_year_id = request.GET.get("school_year", "all")
    selected_district_id = request.GET.get("district", "all")

    # --- Load dropdown data ---
    school_years = School_Year.objects.all().order_by("-sy_start")
    districts = District.objects.all().order_by("districtname")

    # --- Base queryset ---
    admissions = Admission.objects.all()

    # --- Apply School Year Filter ---
    if selected_school_year_id != "all":
        admissions = admissions.filter(sy_id_id=selected_school_year_id)

    # --- Apply District Filter (based on Faculty, NOT Learning Center) ---
    if selected_district_id != "all":
        admissions = admissions.filter(
            faculty_id__teacher__district_id=selected_district_id
        )

    # --- Aggregate Faculty Summary (group by faculty_id) ---
    faculty_summary = (
        admissions.values(
            "faculty_id__first_name",
            "faculty_id__last_name",
            "faculty_id__profile_pic",
            "faculty_id__teacher__district_id__districtname",
        )
        .annotate(
            total_students=Count("id"),
            male_students=Count("id", filter=Q(student_id__student__gender="Male")),
            female_students=Count("id", filter=Q(student_id__student__gender="Female")),
            potential=Count("id", filter=Q(admission_status="Potential")),
            registered=Count("id", filter=Q(admission_status="Registered")),
            enrolled_in_lis=Count("id", filter=Q(admission_status="Enrolled in LIS")),
            completer=Count("id", filter=Q(admission_status="Completer")),
            noncompleter=Count("id", filter=Q(admission_status="Non-Completer")),
            aeregistrants=Count("id", filter=Q(admission_status="AE Registrants")),
            aetakers=Count("id", filter=Q(admission_status="AE Takers")),
            passer=Count("id", filter=Q(admission_status="Passer")),
            nonpasser=Count("id", filter=Q(admission_status="Non-Passer")),
        )
        .order_by("faculty_id__last_name")
    )

    # --- Compute Grand Totals ---
    total_students = sum(f["total_students"] for f in faculty_summary)
    total_male = sum(f["male_students"] for f in faculty_summary)
    total_female = sum(f["female_students"] for f in faculty_summary)

    total_potential = sum(f["potential"] for f in faculty_summary)
    total_registered = sum(f["registered"] for f in faculty_summary)
    total_enrolled_in_lis = sum(f["enrolled_in_lis"] for f in faculty_summary)
    total_completer = sum(f["completer"] for f in faculty_summary)
    total_noncompleter = sum(f["noncompleter"] for f in faculty_summary)
    total_aeregistrants = sum(f["aeregistrants"] for f in faculty_summary)
    total_aetakers = sum(f["aetakers"] for f in faculty_summary)
    total_passer = sum(f["passer"] for f in faculty_summary)
    total_nonpasser = sum(f["nonpasser"] for f in faculty_summary)

    # --- Prepare context for template ---
    context = {
        "school_years": school_years,
        "districts": districts,
        "selected_school_year_id": selected_school_year_id,
        "selected_district_id": selected_district_id,
        "faculty_summary": faculty_summary,
        # Totals for footer
        "total_students": total_students,
        "total_male": total_male,
        "total_female": total_female,
        "total_potential": total_potential,
        "total_registered": total_registered,
        "total_enrolled_in_lis": total_enrolled_in_lis,
        "total_completer": total_completer,
        "total_noncompleter": total_noncompleter,
        "total_aeregistrants": total_aeregistrants,
        "total_aetakers": total_aetakers,
        "total_passer": total_passer,
        "total_nonpasser": total_nonpasser,
    }

    return render(request, "hod/teacher_student_summary.html", context)

def DOWNLOAD_TEACHER_STUDENT_SUMMARY(request):
    selected_school_year_id = request.GET.get("school_year", "all")
    selected_district_id = request.GET.get("district", "all")

    admissions = Admission.objects.all()

    if selected_school_year_id != "all":
        admissions = admissions.filter(sy_id_id=selected_school_year_id)

    if selected_district_id != "all":
        admissions = admissions.filter(
            learning_center_id__faculty_id__teacher__district_id=selected_district_id
        )

    faculty_summary = (
        admissions.values(
            "learning_center_id__faculty_id__first_name",
            "learning_center_id__faculty_id__last_name",
            "learning_center_id__faculty_id__teacher__district_id__districtname",
        )
        .annotate(
            total_students=Count("id"),
            male_students=Count("id", filter=Q(student_id__student__gender="Male")),
            female_students=Count("id", filter=Q(student_id__student__gender="Female")),
            potential=Count("id", filter=Q(admission_status="Potential")),
            registered=Count("id", filter=Q(admission_status="Registered")),
            enrolled_in_lis=Count("id", filter=Q(admission_status="Enrolled in LIS")),
            completer=Count("id", filter=Q(admission_status="Completer")),
            noncompleter=Count("id", filter=Q(admission_status="Non-Completer")),
            aeregistrants=Count("id", filter=Q(admission_status="AE Registrants")),
            aetakers=Count("id", filter=Q(admission_status="AE Takers")),
            passer=Count("id", filter=Q(admission_status="Passer")),
            nonpasser=Count("id", filter=Q(admission_status="Non-Passer")),
        )
        .order_by("learning_center_id__faculty_id__last_name")
    )

    # --- Create Excel workbook ---
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Teacher Student Summary"

    # Header
    headers = [
        "Faculty Name", "District", "Total", "Male", "Female", "Potential", "Registered",
        "Enrolled in LIS", "Completer", "Non-Completer", "AE Registrants",
        "AE Takers", "Passer", "Non-Passer"
    ]
    ws.append(headers)

    # Apply style to header
    header_font = Font(bold=True)
    for col in range(1, len(headers) + 1):
        ws.cell(row=1, column=col).font = header_font
        ws.cell(row=1, column=col).alignment = Alignment(horizontal="center")

    # Data rows
    for f in faculty_summary:
        ws.append([
            f"{f['learning_center_id__faculty_id__last_name']}, {f['learning_center_id__faculty_id__first_name']}",
            f["learning_center_id__faculty_id__teacher__district_id__districtname"],
            f["total_students"],
            f["male_students"],
            f["female_students"],
            f["potential"],
            f["registered"],
            f["enrolled_in_lis"],
            f["completer"],
            f["noncompleter"],
            f["aeregistrants"],
            f["aetakers"],
            f["passer"],
            f["nonpasser"],
        ])

    # Auto-adjust column widths
    for col in ws.columns:
        max_length = 0
        column = get_column_letter(col[0].column)
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    # --- Response as Excel file ---
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="Teacher_Student_Summary.xlsx"'
    wb.save(response)
    return response

def export_students_excel(request):
    learning_center = request.GET.get('learning_center')
    programtype = request.GET.get('programtype')
    status = request.GET.get('status')
    teacher = request.GET.get('teacher')
    
    admissions = Admission.objects.all()
    
    if learning_center:
        admissions = admissions.filter(learning_center_id=learning_center)
    if programtype:
        admissions = admissions.filter(programtype_id=programtype)
    if status:
        admissions = admissions.filter(admission_status=status)
    if teacher:
        admissions = admissions.filter(student_id__teacher__id=teacher)
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Students"

    headers = ['ID', 'Name', 'Gender', 'Age', 'Mobile No', 'Learning Center', 'Program', 'Status']
    ws.append(headers)

    for adm in admissions:
        ws.append([
            adm.student_id_id or '',  # If None, leave blank
            f"{adm.student_id.last_name if adm.student_id else ''}, {adm.student_id.first_name if adm.student_id else ''}",
            adm.student_id.student.gender if adm.student_id and adm.student_id.student else '',
            adm.student_age or '',
            adm.student_id.student.mobile_no if adm.student_id and adm.student_id.student else '',
            adm.learning_center_id.lc_name if adm.learning_center_id else '',
            adm.programtype_id.programtype_name if adm.programtype_id else '',
            adm.admission_status if adm.transfer != 'PENDING' else 'PENDING TRANSFER',
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=students.xlsx'
    wb.save(response)
    return response

def ADD_LIVELIHOOD_PROGRAM(request):
    # Load categories and existing programs for the template
    categories = LivelihoodCategory.objects.all().order_by("livelihoodcategory_name")
    livelihood_programs = LivelihoodProgram.objects.select_related("category").order_by(
        "category__livelihoodcategory_name", "program_name"
    )

    if request.method == "POST":
        category_id = request.POST.get("category_id")
        program_name = request.POST.get("program_name", "").strip()

        if not category_id or not program_name:
            messages.error(request, "Category and Program Name are required.")
            return redirect("add_livelihood_program")

        category = get_object_or_404(LivelihoodCategory, id=category_id)

        # Create new program
        LivelihoodProgram.objects.create(
            category=category,
            program_name=program_name,
        )

        messages.success(request, "Livelihood program successfully added!")
        return redirect("add_livelihood_program")

    context = {
        "categories": categories,
        "livelihood_programs": livelihood_programs,
    }
    return render(request, "hod/add_livelihood_program.html", context)

def EDIT_LIVELIHOOD_PROGRAM(request, id):
    program = get_object_or_404(LivelihoodProgram, id=id)
    categories = LivelihoodCategory.objects.all().order_by("livelihoodcategory_name")

    if request.method == "POST":
        category_id = request.POST.get("category_id")
        program_name = request.POST.get("program_name", "").strip()

        if not category_id or not program_name:
            messages.error(request, "Category and Program Name are required.")
            return redirect("edit_livelihood_program", id=program.id)

        category = get_object_or_404(LivelihoodCategory, id=category_id)

        program.category = category
        program.program_name = program_name
        program.save()

        messages.success(request, "Livelihood program successfully updated!")
        return redirect("add_livelihood_program")  # back to list page

    context = {
        "program": program,
        "categories": categories,
    }
    return render(request, "hod/edit_livelihood_program.html", context)

# def VIEW_LIVELIHOOD_PROGRAM(request):
#     programtype = ProgramType.objects.all()
#     # print(program)
#     context = {
#         'programtype':programtype,
#     }
#     return render(request, 'hod/view_program.html', context)

# def EDIT_LIVELIHOOD_PROGRAM(request, id):
#     program = Program.objects.all()
#     programtype = ProgramType.objects.get(id = id)
#     programcategory = ProgramCategory.objects.filter(id=programtype.programcategory_id_id)


#     context = {
#         'programtype':programtype,
#         'program':program,
#         'programcategory':programcategory
#     }
    
#     return render(request, 'hod/edit_program.html', context)

# def UPDATE_LIVELIHOOD_PROGRAM(request):
#     if request.method == "POST":
#         programtype_id = request.POST.get('programtype_id')
#         program_id = request.POST.get('program_id')
#         programcategory_id = request.POST.get('programcategory_id')
#         programtype_name = request.POST.get('program_name')
        
#         program = ProgramType.objects.get(id=programtype_id)
#         program.programtype_name = programtype_name
#         program.programcategory_id_id = programcategory_id
#         program.program_id_id = program_id
#         program.save()
        
#         messages.success(request, "Program successfully upated")
#         return redirect('view_program')
    
#     return render(request, 'hod/edit_program.html')
