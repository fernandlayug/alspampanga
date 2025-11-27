from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):
    USER = (
        ('1', 'HOD'),
        ('2', 'TEACHER'),
        ('3', 'STUDENT'),
    )
    user_type = models.CharField(choices=USER, max_length=50,default='1')
    profile_pic = models.ImageField(upload_to='media/profile_pic')
    email = models.EmailField(blank=True, null=True, unique=True)  # Update this line

class Program(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    
class School_Year(models.Model):
    sy_start = models.DateField()
    sy_end = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.sy_start.year}-{self.sy_end.year}"
    
class Region(models.Model):
    region_name = models.CharField(max_length=100)
    region_description = models.CharField(max_length=100)
    
    def __str__(self):
        return self.region_name

class Province(models.Model):
    region_id = models.ForeignKey(Region, on_delete=models.CASCADE)
    province_name = models.CharField(max_length=100)
  
    def __str__(self):
        return self.province_name
    

class Sector(models.Model):
    sectorname = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.sectorname


class Municipality(models.Model):
    municipality_name = models.CharField(max_length=100)
    province_id = models.ForeignKey(Province,on_delete=models.CASCADE)

    def __str__(self):
        return self.municipality_name

class Barangay(models.Model):
    municipality_id = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    barangay_name = models.CharField(max_length=100)
  
    def __str__(self):
        return self.barangay_name
    
class District(models.Model):
    districtname = models.CharField(max_length=100)
    region_id = models.ForeignKey(Region, on_delete=models.CASCADE)
    province_id = models.ForeignKey(Province, on_delete=models.CASCADE)
    municipality_id = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    sector_id = models.ForeignKey(Sector, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.districtname
    
class Learning_Center(models.Model):
    clc_no = models.CharField(max_length=50, default="")
    clc_type = models.CharField(max_length=50,default="")
    lc_name = models.CharField(max_length=100)
    lc_location =models.CharField(max_length=100)
    region_id = models.ForeignKey(Region, on_delete=models.CASCADE)
    province_id = models.ForeignKey(Province, on_delete=models.CASCADE)
    municipality_id = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    district_id = models.ForeignKey(District, on_delete=models.CASCADE)  # Foreign key to District
    sector_id = models.ForeignKey(Sector, on_delete=models.CASCADE, null=True, blank=True)
    barangay_id = models.ForeignKey(Barangay, on_delete=models.CASCADE)
    faculty_id = models.ForeignKey(CustomUser, on_delete=models.DO_NOTHING, null=True)
    status=  models.CharField(max_length=50,default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    

class Student(models.Model):
    lrn = models.CharField(max_length=12, null=True, blank=True)
    middlename = models.CharField(max_length=50, null=True, blank=True)
    extension_name = models.CharField(max_length=10, null=True, blank=True) 
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    gender = models.CharField(max_length=6)
    dob = models.DateField(null=True, blank=True)
    placebirth = models.CharField(max_length=100, null=True, blank=True)
    religion = models.CharField(max_length=50, null=True, blank=True)
    civil_status = models.CharField(max_length=15)
    mother_tongue = models.CharField(max_length=50, null=True, blank=True)
    f_lname = models.CharField(max_length=50, null=True, blank=True)
    f_fname = models.CharField(max_length=50, null=True, blank=True)
    f_mname = models.CharField(max_length=50, null=True, blank=True)
    f_occupation = models.CharField(max_length=100, null=True, blank=True)
    m_lname = models.CharField(max_length=50, null=True, blank=True)
    m_fname = models.CharField(max_length=50, null=True, blank=True)
    m_mname = models.CharField(max_length=50, null=True, blank=True)
    m_occupation = models.CharField(max_length=100, null=True, blank=True)
    g_lname = models.CharField(max_length=50, null=True, blank=True)
    g_fname = models.CharField(max_length=50, null=True, blank=True)
    g_mname = models.CharField(max_length=50, null=True, blank=True)
    g_occupation = models.CharField(max_length=100, null=True, blank=True)
    region_id = models.ForeignKey(Region, on_delete=models.CASCADE)
    province_id = models.ForeignKey(Province, on_delete=models.CASCADE)
    municipality_id = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    barangay_id = models.ForeignKey(Barangay, on_delete=models.CASCADE)
    mobile_no = models.CharField(max_length=15)
    pwd = models.IntegerField(null=True, blank=True)
    pwd_type = models.CharField(max_length=100, null=True, blank=True)
    pwd_id = models.IntegerField(null=True, blank=True)
    fourps = models.IntegerField(null=True, blank=True)
    fourps_no = models.CharField(max_length=300, null=True, blank=True)
    indigenous = models.IntegerField(null=True, blank=True)
    indigenous_name = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.admin.first_name + " " + self.admin.last_name
    
class Teacher(models.Model):
    admin = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    region_id = models.ForeignKey(Region, on_delete=models.CASCADE)
    province_id = models.ForeignKey(Province, on_delete=models.CASCADE)
    municipality_id = models.ForeignKey(Municipality, on_delete=models.DO_NOTHING)
    barangay_id = models.ForeignKey(Barangay, on_delete=models.CASCADE)
    district_id = models.ForeignKey(District, on_delete=models.CASCADE,blank=True, null=True)
    gender = models.CharField(max_length=6)
    mobile = models.CharField(max_length=15)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.admin.username
    
    
class Intervention(models.Model):
    intervention_name = models.CharField(max_length=150)
    intervention_details = models.TextField()
    
class ProgramCategory(models.Model):
    program_id = models.ForeignKey(Program, on_delete=models.CASCADE)
    programcategory_name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.programcategory_name

class ProgramType(models.Model):
    program_id = models.ForeignKey(Program, on_delete=models.CASCADE)
    programcategory_id = models.ForeignKey(ProgramCategory, on_delete=models.CASCADE)
    programtype_name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.programtype_name
    
class ModeofDelivery(models.Model):
    mode_name = models.CharField(max_length=100)
    mode_detail = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.mode_name
    
class Admission(models.Model):
    student_id = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    sy_id = models.ForeignKey(School_Year, on_delete=models.CASCADE)
    program_id = models.ForeignKey(Program, on_delete=models.CASCADE, null=True)
    municipality_id = models.ForeignKey(Municipality, on_delete=models.CASCADE)
    learning_center_id =models.ForeignKey(Learning_Center, on_delete=models.CASCADE,related_name="current_center", null=True)
    intervention_id = models.ForeignKey(Intervention, on_delete=models.CASCADE, null=True)
    faculty_id = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_students")
    programcategory_id = models.ForeignKey(ProgramCategory, on_delete=models.CASCADE, null=True)
    programtype_id = models.ForeignKey(ProgramType, on_delete=models.CASCADE, null=True)
    elem_grade_level = models.IntegerField(null=True, blank=True)
    jhs_grade_level = models.IntegerField(null=True, blank=True)
    shs_grade_level = models.IntegerField(null=True, blank=True)
    reason_not_attending = models.CharField(max_length=180,default="")
    reason_not_attending_others = models.CharField(max_length=180,default="", null=True, blank=True)
    als_program_attended = models.IntegerField(null=True, blank=True)
    als_programtype_attended = models.CharField(max_length=100, default="", null=True, blank=True)
    als_program_completed = models.IntegerField(null=True, blank=True)
    als_program_reason_uncompleted = models.CharField(max_length=100, default="", null=True, blank=True)
    distance_home_school = models.IntegerField(null=True, blank=True)
    travel_time = models.IntegerField(null=True, blank=True)
    transportation_type = models.CharField(max_length=30,default="")
    days_available = models.IntegerField(null=True, blank=True)
    mon_available = models.IntegerField(null=True, blank=True)
    tue_available = models.IntegerField(null=True, blank=True)
    wed_available = models.IntegerField(null=True, blank=True)
    thu_available = models.IntegerField(null=True, blank=True)
    fri_available = models.IntegerField(null=True, blank=True)
    sat_available = models.IntegerField(null=True, blank=True)
    sun_available = models.IntegerField(null=True, blank=True)
    mon_start = models.TimeField(null=True, blank=True)
    mon_end   = models.TimeField(null=True, blank=True)

    tue_start = models.TimeField(null=True, blank=True)
    tue_end   = models.TimeField(null=True, blank=True)

    wed_start = models.TimeField(null=True, blank=True)
    wed_end   = models.TimeField(null=True, blank=True)

    thu_start = models.TimeField(null=True, blank=True)
    thu_end   = models.TimeField(null=True, blank=True)

    fri_start = models.TimeField(null=True, blank=True)
    fri_end   = models.TimeField(null=True, blank=True)

    sat_start = models.TimeField(null=True, blank=True)
    sat_end   = models.TimeField(null=True, blank=True)

    sun_start = models.TimeField(null=True, blank=True)
    sun_end   = models.TimeField(null=True, blank=True)


    
    mode_id = models.ForeignKey(ModeofDelivery, on_delete=models.CASCADE, null=True)
    mode_blended = models.IntegerField(null=True, blank=True)
    mode_online = models.IntegerField(null=True, blank=True)
    mode_homeschooling = models.IntegerField(null=True, blank=True)
    mode_modular_print = models.IntegerField(null=True, blank=True)
    mode_modular_digital = models.IntegerField(null=True, blank=True)
    mode_rbt = models.IntegerField(null=True, blank=True)
    mode_tv = models.IntegerField(null=True, blank=True)
    
    student_age = models.IntegerField(null=True, blank=True)
    prev_learning_center_id = models.ForeignKey(Learning_Center,on_delete=models.CASCADE, related_name="previous_center", blank=True, null=True)
    
 
    admission_status = models.CharField(max_length=10,default="")
    potential_status=models.IntegerField(null=True, blank=True)
    potential_date=models.DateField(null=True, blank=True)
   
    registered_status=models.IntegerField(null=True, blank=True)
    registered_date=models.DateField(null=True, blank=True)

    enrolledlis_status=models.IntegerField(null=True, blank=True)
    enrolledlis_date=models.DateField(null=True, blank=True)

    completer_status=models.IntegerField(null=True, blank=True)
    completer_date=models.DateField(null=True, blank=True)

    noncompleter_status=models.IntegerField(null=True, blank=True)
    noncompleter_date=models.DateField(null=True, blank=True)

    aeregistrants_status=models.IntegerField(null=True, blank=True)
    aeregistrants_date=models.DateField(null=True, blank=True)

    aetesttaker_status=models.IntegerField(null=True, blank=True)
    aetesttaker_date=models.DateField(null=True, blank=True)

    passer_status=models.IntegerField(null=True, blank=True)
    passer_date=models.DateField(null=True, blank=True)

    nonpasser_status=models.IntegerField(null=True, blank=True)
    nonpasser_date=models.DateField(null=True, blank=True)

    transfer = models.CharField(max_length=50, default="", null=True)
    transfer_history = models.TextField(null=True, blank=True)

    # Other Attributes
  
    type_school_attended = models.IntegerField(null=True, blank=True)     
    internet_access = models.IntegerField(null=True, blank=True)     

      

class LivelihoodCategory(models.Model):
    livelihoodcategory_name = models.CharField(max_length=100, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class LivelihoodProgram(models.Model):
    category = models.ForeignKey(LivelihoodCategory, on_delete=models.CASCADE)
    program_name = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.program_name} ({self.category.livelihoodcategory_name})"

class Livelihood(models.Model):
    livelihoodcategory_id=models.ForeignKey(LivelihoodCategory, on_delete=models.CASCADE)
    livelihoodprogram_id = models.ForeignKey(LivelihoodProgram, on_delete=models.CASCADE)
    
    region_id = models.ForeignKey(Region, on_delete=models.CASCADE)
    province_id = models.ForeignKey(Province, on_delete=models.CASCADE)
    municipality_id = models.ForeignKey(Municipality, on_delete=models.DO_NOTHING)
    barangay_id = models.ForeignKey(Barangay, on_delete=models.CASCADE)
    district_id = models.ForeignKey(District, on_delete=models.CASCADE)
    faculty_id = models.ForeignKey(CustomUser, on_delete=models.DO_NOTHING, null=True)
    venue = models.CharField(max_length=100,default="")
    # livelihood_name = models.CharField(max_length=100,default="")
    program_start = models.DateField()
    program_end = models.DateField()
    participant_male = models.IntegerField()
    participant_female = models.IntegerField()
    sponsor = models.CharField(max_length=100,default="")
    storage_link = models.URLField(max_length=500, blank=True, null=True)