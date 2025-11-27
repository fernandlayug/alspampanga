from django.shortcuts import render,redirect, HttpResponse
from app.backend import EmailBackEnd
from django.contrib.auth import authenticate,logout,login
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from app.models import CustomUser
from django.http import JsonResponse
from app.models import LivelihoodProgram, District, Teacher, Learning_Center, School_Year, ProgramCategory, ProgramType, Province, Municipality, Barangay
from django.template.loader import render_to_string

def BASE(request):
       
        return render(request,'base.html')

def HOMEPAGE(request):
    return render(request,'homepage.html')

def ABOUT(request):
    return render(request,'about.html')

def LOGIN(request):
    return render(request,'login.html')



def doLogin(request):
    if request.method == "POST":
        username = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request=request, username=username, password=password)

        if user!=None:
            login(request, user)
            user_type = user.user_type
            if user_type == '1':
                return redirect('hod_home')
                # pass
            elif user_type == '2':
                return redirect('teacher_home')
                # pass
            elif user_type == '3':
                return redirect('student_home')
                # pass
            else:
                #message
                messages.error(request, 'Email  and Password are Invalid')
                return redirect('login')
        else:
        #message
            messages.error(request, 'Email  and Password are Invalid')
            return redirect('login')
    
def doLogout(request):
    logout(request)
    return redirect('homepage')

@login_required(login_url='/')  
def PROFILE(request):
    user = CustomUser.objects.get(id = request.user.id)
    
    context = {
        "user":user,

    }
    return render(request, 'profile.html', context)

@login_required(login_url='/')
def PROFILE_UPDATE(request):
    if request.method == "POST":
        profile_pic = request.FILES.get('profile_pic')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        username = request.POST.get('username')
        password = request.POST.get('password')
        # print(profile_pic, first_name, last_name, email, username, password)
        
        try:
            customuser = CustomUser.objects.get(id = request.user.id)

            customuser.first_name = first_name
            customuser.last_name = last_name
            
            if password !=None and password != "":
                customuser.set_password(password)
            
            if profile_pic !=None and profile_pic != "":
                customuser.profile_pic = profile_pic

            customuser.save()
            messages.success(request,'Your Profile updated successfully!')
            return redirect('profile')
        except:
            messages.error(request, 'Failed to update your profile')
    return render(request,'profile.html')    


def get_districts(request):
    if request.method == 'GET' and 'municipality_id' in request.GET:
        municipality_id = request.GET.get('municipality_id')
        districts = District.objects.filter(municipality_id_id=municipality_id)
        options = '<option value="">Select District</option>'
        for district in districts:
            options += f'<option value="{district.id}">{district.districtname}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})
    
def get_sector(request):
    district_id = request.GET.get('district_id')
    try:
        district = District.objects.get(id=district_id)
        sector_id = district.sector_id_id  # Assuming sector_id is a ForeignKey in District model
        data = {
            'sector_id': sector_id
        }
        return JsonResponse(data)
    except District.DoesNotExist:
        return JsonResponse({'error': 'District not found'}, status=404)
    
    
def get_teachers(request):
    if request.method == 'GET' and 'municipality_id' in request.GET:
        municipality_id = request.GET.get('municipality_id')
        teachers = Teacher.objects.filter(municipality_id_id=municipality_id)
        options = '<option value="">Select Teacher</option>'
        for teacher in teachers:
            options += f'<option value="{teacher.admin_id}">{teacher.admin.first_name} {teacher.admin.last_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})


def get_learningcenter(request):
    if request.method == 'GET' and 'municipality_id' in request.GET:
        municipality_lc_id = request.GET.get('municipality_id')
        learningcenters = Learning_Center.objects.filter(municipality_id_id=municipality_lc_id)
        options = '<option value="">Select Learning Center</option>'
        for learningcenter in learningcenters:
            options += f'<option value="{learningcenter.id}">{learningcenter.lc_name} - {learningcenter.faculty_id.first_name} {learningcenter.faculty_id.last_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})
    
def get_programcategory(request):
    if request.method == 'GET' and 'program_id' in request.GET:
        program_id = request.GET.get('program_id')
        programcategorys = ProgramCategory.objects.filter(program_id=program_id)
        options = '<option value="">Select Program Category</option>'
        for programcategory in programcategorys:
            options += f'<option value="{programcategory.id}">{programcategory.programcategory_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})
    
def get_programtype(request):
    if request.method == 'GET' and 'programcategory_id' in request.GET:
        programcategory_id = request.GET.get('programcategory_id')
        programtypes = ProgramType.objects.filter(programcategory_id_id=programcategory_id)
        options = '<option value="">Select Program Category</option>'
        for programtype in programtypes:
            options += f'<option value="{programtype.id}">{programtype.programtype_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})
    

def get_province(request):
    if request.method == 'GET' and 'region_id' in request.GET:
        region_id = request.GET.get('region_id')
        provinces = Province.objects.filter(region_id_id=region_id)
        options = '<option value="">Select Province</option>'
        for province in provinces:
            options += f'<option value="{province.id}">{province.province_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})

def get_municipality(request):
    if request.method == 'GET' and 'province_id' in request.GET:
        province_id = request.GET.get('province_id')
        municipalitys = Municipality.objects.filter(province_id_id=province_id)
        options = '<option value="">Select Municipality</option>'
        for municipality in municipalitys:
            options += f'<option value="{municipality.id}">{municipality.municipality_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})

def get_barangay(request):
    if request.method == 'GET' and 'municipality_id' in request.GET:
        municipality_id = request.GET.get('municipality_id')
        barangays = Barangay.objects.filter(municipality_id_id=municipality_id)
        options = '<option value="">Select Barangay</option>'
        for barangay in barangays:
            options += f'<option value="{barangay.id}">{barangay.barangay_name}</option>'
        return JsonResponse({'options': options})
    else:
        return JsonResponse({'error': 'Invalid request'})

def get_learningcenter_details(request):
    learning_center_id = request.GET.get('learning_center_id')
    if learning_center_id:
        learning_center = Learning_Center.objects.get(id=learning_center_id)
        details = {
            'name': learning_center.lc_name,
            'address': learning_center.lc_location,
            'barangay': learning_center.barangay_id.barangay_name,
            'faculty_firstname':learning_center.faculty_id.first_name,
            'faculty_lastname':learning_center.faculty_id.last_name
            # Add other details you want to display
        }
        return JsonResponse({'details': details})
    else:
        return JsonResponse({'details': {}})
    
def get_faculty_details(request):

    if request.method == 'GET' and 'faculty_id' in request.GET:
        faculty_id = request.GET.get('faculty_id')
        try:
            teacher = Teacher.objects.select_related('admin').get(admin_id=faculty_id)
            details = {
                'first_name': teacher.admin.first_name,
                'last_name': teacher.admin.last_name,
            }
            return JsonResponse({'details': details})
        
        except Teacher.DoesNotExist:
            return JsonResponse({'error': 'Teacher not found'}, status=404)

    return JsonResponse({'error': 'Invalid request'}, status=400)

def get_livelihood_programs(request):
    category_id = request.GET.get('category_id')
    programs = LivelihoodProgram.objects.filter(category_id=category_id).order_by('program_name')

    # Render <option> tags as a small partial
    options_html = render_to_string('partials/_livelihood_program_options.html', {
        'programs': programs
    })

    return JsonResponse({'options': options_html})