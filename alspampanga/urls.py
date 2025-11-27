"""
URL configuration for alspampanga project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views

from .import views,hod_views,teacher_view,student_view

urlpatterns = [
    
    path('admin/', admin.site.urls),
    path('',views.HOMEPAGE,name='homepage'),
    path('activate/<uidb64>/<token>', student_view.activate, name='activate'),
    path('about',views.ABOUT,name='about'),
    path('base/',views.BASE,name='base'),
    path('registration',student_view.REGISTRATION, name='registration'),
    path('registrationbypass',student_view.REGISTRATION_BYPASS, name='registration_bypass'),
    path('get_districts/', views.get_districts, name='get_districts'),
    path('get_teachers/', views.get_teachers, name='get_teachers'),
    path('get_learningcenter/', views.get_learningcenter, name='get_learningcenter'),
    path('get_programcategory/', views.get_programcategory, name='get_programcategory'),
    path('get_programtype/', views.get_programtype, name='get_programtype'),
    path('get_province/', views.get_province, name='get_province'),
    path('get_municipality/', views.get_municipality, name='get_municipality'),
    path('get_barangay/', views.get_barangay, name='get_barangay'),
    path('get_sector/', views.get_sector, name='get_sector'),
    path('get-learningcenter-details/', views.get_learningcenter_details, name='get_learningcenter_details'),
    path('get-faculty-details/', views.get_faculty_details, name='get_faculty_details'),
    path('ajax/get-livelihood-programs/', views.get_livelihood_programs, name='get_livelihood_programs'),
 
    #Login
    path('login',views.LOGIN,name='login'),
    path('doLogin', views.doLogin, name='doLogin'),
    path('doLogout', views.doLogout, name='logout'),

    #Profile Update
    path('profile', views.PROFILE,name='profile'),
    path('profile/update',views.PROFILE_UPDATE, name='profile_update'),

    #Hod Panel
    path('Hod/Home', hod_views.HOME, name='hod_home'),
    path('Hod/Student/Add', hod_views.ADD_STUDENT, name='add_student'),
    path('Hod/Student/View', hod_views.VIEW_STUDENT,name='view_student'),
    path('Hod/Student/ViewAll', hod_views.VIEWALL_STUDENT,name='viewall_student'),

    path('Hod/Student/Delete/<str:admin>', hod_views.DELETE_STUDENT, name='delete_student'),
    path('Hod/Program/Add', hod_views.ADD_PROGRAM, name='add_program'),
    path('Hod/Program/View', hod_views.VIEW_PROGRAM, name='view_program'),
    path('Hod/Program/Edit/<str:id>', hod_views.EDIT_PROGRAM, name='edit_program'),
    path('Hod/Program/Update', hod_views.UPDATE_PROGRAM, name='update_program'),
    path('Hod/Program/Delete/<str:id>',hod_views.DELETE_PROGRAM,name='delete_program'),
    path('Hod/Teacher/Add', hod_views.ADD_TEACHER, name='add_teacher'),
    path('Hod/Teacher/View', hod_views.VIEW_TEACHER, name='view_teacher'),
    path('Hod/Teacher/Edit/<str:id>', hod_views.EDIT_TEACHER, name='edit_teacher'),
    path('Hod/Teacher/Update', hod_views.UPDATE_TEACHER, name='update_teacher'),
    path('Hod/Teacher/Delete/<str:admin>', hod_views.DELETE_TEACHER, name='delete_teacher'),
    path('Hod/SchoolYear/Add', hod_views.ADD_SCHOOLYEAR, name='add_schoolyear'),
    path('Hod/SchoolYear/View', hod_views.VIEW_SCHOOLYEAR, name='view_schoolyear'),
    path('Hod/SchoolYear/Edit/<str:id>', hod_views.EDIT_SCHOOLYEAR, name='edit_schoolyear'),
    path('Hod/SchoolYear/Update', hod_views.UPDATE_SCHOOLYEAR, name='update_schoolyear'),
    path('Hod/SchoolYear/Delete/<str:id>', hod_views.DELETE_SCHOOLYEAR, name='delete_schoolyear'),
    path('Hod/LearningCenter/Add', hod_views.ADD_LEARNINGCENTER, name='add_learningcenter'),
    path('Hod/LearningCenter/View', hod_views.VIEW_LEARNINGCENTER, name='view_learningcenter'),
    path('Hod/LearningCenter/Delete<str:id>', hod_views.DELETE_LEARNINGCENTER, name='delete_learningcenter'),
    path('Hod/LearningCenter/Edit/<str:id>', hod_views.EDIT_LEARNINGCENTER, name='edit_learningcenter'),
    path('Hod/LearningCenter/Update', hod_views.UPDATE_LEARNINGCENTER, name='update_learningcenter'),
    path('Hod/Student/View/search', hod_views.search_students, name='search_students'),
    path('Hod/Student/View/SearchTeacher', hod_views.search_teachers, name='search_teachers'),
    path('Hod/Student/View/SearchLC', hod_views.search_learningcenter, name='search_learningcenter'),
    path('Hod/Student/View/download', hod_views.DOWNLOADSTUDENTS, name='download_student'),
    path('Hod/Student/View/downloadTeacher', hod_views.DOWNLOADTEACHERS, name='download_teacher'),
    path('Hod/Student/View/downloadLearningCenter', hod_views.DOWNLOADLEARNINGCENTERS, name='download_learningcenter'),
    path('Hod/Student/View/StudentDetails/<str:id>', hod_views.STUDENTDETAILS, name='student_details'),
    path('Hod/Student/View/TeacherDetails/<str:id>', hod_views.TEACHERDETAILS, name='teacher_details'),
    path('Hod/District/Add', hod_views.ADD_DISTRICT, name='add_district'),
    path('Hod/District/View', hod_views.VIEW_DISTRICT, name='view_district'),
    path('Hod/District/Edit/<str:id>', hod_views.EDIT_DISTRICT, name='edit_district'),
    path('Hod/District/Update', hod_views.UPDATE_DISTRICT, name='update_district'),
    path('Hod/District/Delete<str:id>', hod_views.DELETE_DISTRICT, name='delete_district'),
    path('Hod/District/search', hod_views.search_district, name='search_district'),
    path('Hod/District/downloaddistrict', hod_views.DOWNLOADDISTRICT, name='download_district'),
    path('Hod/Livelihood/View', hod_views.VIEW_ALLLIVELIHOODPROGRAM, name='view_alllivelihoodprogram'),
    path('Hod/Livelihood/search', hod_views.search_hod_livelihoodprogram, name='search_hod_livelihoodprogram'),
    path('Hod/Livelihood/download', hod_views.HOD_DOWNLOADLIVELIHOOD_ALL, name='hod_downloadlivelihood_all'),
    path('Hod/Admission/View', hod_views.VIEW_STUDENTADMISSION_ADMIN, name='view_studentadmission_admin'),
    path('Hod/Teacher/SummaryStudent', hod_views.TEACHER_STUDENT_SUMMARY, name='teacher_student_summary'),
    path('Hod/Teacher/SummaryStudent/Download/', hod_views.DOWNLOAD_TEACHER_STUDENT_SUMMARY, name='download_teacher_summary'),
    path('students/export/', hod_views.export_students_excel, name='export_students_excel'),
    path('Hod/Livelihood/LivelihoodProgram/Add', hod_views.ADD_LIVELIHOOD_PROGRAM, name='add_livelihood_program'),
    path('Hod/Livelihood/LivelihoodProgram/Edit/<int:id>/', hod_views.EDIT_LIVELIHOOD_PROGRAM, name='edit_livelihood_program'),

       
    #Student Panel
    path('Student/Home',student_view.HOME, name='student_home'),
    path('Student/View',student_view.BASIC_INFORMATION, name='basic_information'),
    path('Student/Update',student_view.UPDATE_INFORMATION, name='update_information'),
    path('Student/Admission',student_view.ADD_ADMISSION, name='add_admission'),
    path('Student/Admission/View', student_view.VIEW_ADMISSION, name='view_admission'),
    path('Student/termscondition', student_view.TERMSCONDITION, name='termscondition'),


    #Teacher Panel
    path('Teacher/Home', teacher_view.HOME, name='teacher_home'),
    path('Teacher/Admission/View', teacher_view.VIEW_STUDENTADMISSION, name='view_studentadmission'),
    path('Teacher/Admission/Edit/<str:id>', teacher_view.EDIT_STUDENTADMISSION, name='edit_studentadmission'),
    path('Teacher/Admission/Transfer/<str:id>', teacher_view.TRANSFER_STUDENTADMISSION, name='transfer_studentadmission'),
    path('Teacher/Admission/TransferUpdate', teacher_view.UPDATETRANSFER_STUDENTADMISSION, name='updatetransfer_studentadmission'),
    path('Teacher/Admission/TransferIN', teacher_view.VIEW_TRANSFERIN, name='view_transferin'),
    path('Teacher/Admission/TransferOUT', teacher_view.VIEW_TRANSFEROUT, name='view_transferout'),
    path('Teacher/Admission/TransferIN/Accept/<str:id>', teacher_view.ACCEPT_TRANSFER_ADMISSION, name='accept_transfer_admission'),
    path('Teacher/Admission/TransferIN/SaveAcceptTransfer', teacher_view.SAVE_ACCEPT_TRANSFER, name='save_accept_transfer'),
    path('Teacher/Admission/TransferIN/Decline/<str:id>', teacher_view.DECLINE_TRANSFER_ADMISSION, name='decline_transfer_admission'),
    path('Teacher/Admission/Transfer/Cancel/<str:id>', teacher_view.CANCEL_TRANSFER, name='cancel_transfer'),
    path('Teacher/Admission/Transfer/SaveCancel/', teacher_view.SAVE_CANCEL_TRANSFER, name='save_cancel_transfer'),
    path('Teacher/Admission/TransferIN/SaveDecline/', teacher_view.SAVE_DECLINE_TRANSFER_ADMISSION, name='save_decline_transfer_admission'),
    path('Teacher/Admission/Update', teacher_view.UPDATE_STUDENTADMISSION, name='update_studentadmission'),
    path('Teacher/Admission/View/download', teacher_view.DOWNLOADADMISSION, name='download_admission'),
    path('Teacher/Admission/View/pdfview', teacher_view.VIEWPDFADMISSION, name='viewpdf_admission'),
    path('Teacher/Admission/ViewAll', teacher_view.VIEW_ALLSTUDENTADMISSION, name='view_allstudentadmission'),
    path('Teacher/Student/StudentDetails/<str:id>', teacher_view.VIEW_STUDENTDETAILS, name='view_student_details'),
    path('Teacher/Student/StudentInformation/<str:id>', teacher_view.EDIT_STUDENTINFORMATION, name='edit_student_details'),
    path('Teacher/Student/Add', teacher_view.Teacher_ADD_STUDENT, name='teacher_add_student'),
    
    path("Teacher/Student/Update/<int:id>/", teacher_view.UPDATE_STUDENTINFOADMISSION, name="update_studentinfoadmission"),

    path('Teacher/Admission/View/pdfviewall', teacher_view.VIEWPDFADMISSION_ALL, name='viewpdf_admission_all'),
    path('Teacher/Admission/View/downloadall', teacher_view.DOWNLOADADMISSION_ALL, name='download_admission_all'),
    path('Teacher/Student/View/search', teacher_view.search_students_teacherview, name='search_students_teacherview'),
    path('Teacher/Livelihood/Add', teacher_view.ADD_LIVELIHOODPROGRAM, name='add_livelihoodprogram'),
    path('Teacher/Livelihood/View', teacher_view.VIEW_LIVELIHOODPROGRAM, name='view_livelihoodprogram'),
    path('Teacher/Livelihood/Edit/<str:id>', teacher_view.EDIT_LIVELIHOODPROGRAM, name='edit_livelihoodprogram'),
    path('Teacher/Livelihood/Update', teacher_view.UPDATE_LIVELIHOODPROGRAM, name='update_livelihoodprogram'),
    path('Teacher/Livelihood/Delete<str:id>', teacher_view.DELETE_LIVELIHOODPROGRAM, name='delete_livelihoodprogram'),
    path('Teacher/Livelihood/search', teacher_view.search_livelihoodprogram, name='search_livelihoodprogram'),
    path('Teacher/Livelihood/download', teacher_view.DOWNLOADLIVELIHOOD_ALL, name='downloadlivelihood_all'),
    path('Teacher/Register', teacher_view.REGISTRATION_TEACHER, name='registration_teacher'),
    path('Teacher/LearningCenter/Add', teacher_view.ADD_LEARNINGCENTER_TEACHER, name='add_learningcenter_teacher'),
    path('Teacher/LearningCenter/View', teacher_view.VIEW_LEARNINGCENTER_TEACHER, name='view_learningcenter_teacher'),
    path('Teacher/LearningCenter/Edit/<str:id>', teacher_view.EDIT_LEARNINGCENTER_TEACHER, name='edit_learningcenter_teacher'),
    path('Teacher/LearningCenter/Update', teacher_view.UPDATE_LEARNINGCENTER_TEACHER, name='update_learningcenter_teacher'),
    path('Teacher/LearningCenter/Delete<str:id>', teacher_view.DELETE_LEARNINGCENTER_TEACHER, name='delete_learningcenter_teacher'),

    path('Teacher/Student/Edit/<str:id>', teacher_view.EDIT_STUDENT,name='edit_student'),
    path('Teacher/Student/Update',teacher_view.UPDATE_STUDENT,name='update_student'),
    path('Teacher/Student/export-admissions/', teacher_view.export_student_admission_excel, name="export_student_admission_excel"),

       
] + static(settings.MEDIA_URL,document_root = settings.MEDIA_ROOT)
