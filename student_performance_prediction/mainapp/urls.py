from django.urls import path
from . import views

urlpatterns = [

    # ======================
    # PUBLIC
    # ======================
    path("", views.main, name="main"),

    # ======================
    # ADMIN AUTH
    # ======================
    path("admin/login/", views.admin_login, name="admin_login"),
    path("admin/logout/", views.admin_logout, name="admin_logout"),

    # ======================
    # ADMIN DASHBOARD
    # ======================
    path("admin/dashboard/", views.admin_dashboard, name="admin_dashboard"),

    # Student Performance
    path("admin/performance/", views.admin_student_performance, name="performance_dashboard"),
    path("admin/performance/student/<int:id>/", views.student_performance_detail, name="student_performance_detail"),

    # ======================
    # STUDENT MANAGEMENT
    # ======================
    path("admin/students/manage/", views.manage_students, name="manage_students"),
    path("admin/students/add/", views.add_student, name="add_student"),
    path("admin/students/edit/<int:student_id>/", views.edit_student, name="edit_student"),
    path("admin/students/delete/<int:student_id>/", views.delete_student, name="delete_student"),

    # ======================
    # COURSE MANAGEMENT
    # ======================
    path("admin/courses/manage/", views.manage_courses, name="manage_courses"),
    path("admin/courses/delete/<int:course_id>/", views.delete_course, name="delete_course"),

    # ======================
    # QUESTION MANAGEMENT
    # ======================
    path("admin/questions/add/<int:course_id>/", views.add_question, name="add_question"),
    path("admin/questions/view/<int:course_id>/", views.view_questions, name="view_questions"),
    path("admin/questions/edit/<int:question_id>/", views.edit_question, name="edit_question"),
    path("admin/questions/delete/<int:question_id>/", views.delete_question, name="delete_question"),

    # ======================
    # STUDENT AUTH
    # ======================
    path("student/login/", views.student_login, name="student_login"),
    path("student/logout/", views.student_logout, name="student_logout"),

    # ======================
    # STUDENT DASHBOARD
    # ======================
    path("student/dashboard/", views.student_dashboard, name="student_dashboard"),
    path("student/take_test/", views.student_take_test, name="student_take_test"),

    # ✅ MISSING URL ADDED (IMPORTANT)
    path("student/results/", views.student_results, name="student_results"),

    # =========================
    # ADMIN HOMEWORK
    # =========================
    path('admin/add-homework/', views.add_homework, name='add_homework'),

    # =========================
    # STUDENT HOMEWORK
    # =========================
    path('student/homework/', views.student_homework, name='student_homework'),

    # =========================
    # SUBMIT HOMEWORK
    # =========================
    path('student/homework/submit/<int:hw_id>/', views.submit_homework, name='submit_homework'),
    path('admin/homeworks/', views.admin_homework_list, name='admin_homework_list'),
    path('admin/homework/edit/<int:hw_id>/', views.edit_homework, name='edit_homework'),
    path('admin/homework/delete/<int:hw_id>/', views.delete_homework, name='delete_homework'),
    path("edit-submission/<int:hw_id>/",
     views.edit_submission,
     name="edit_submission"),
     path("admin/submissions/",
     views.admin_view_submissions,
     name="admin_view_submissions"),
     path("admin/delete-submission/<int:sub_id>/",
     views.delete_submission,
     name="delete_submission"),
]