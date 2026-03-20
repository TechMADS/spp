# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.db.models import Avg
import random
from .models import Homework
from .models import Course, Question, Option, Student, Test, StudentAnswer, TestResult
from .forms import StudentForm
from django.utils import timezone
from datetime import timedelta
from .models import Homework, Submission

# =========================
# HOME
# =========================
def main(request):
    return render(request, "main.html")

# =========================
# ADMIN AUTH
# =========================
def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user and user.is_superuser:
            login(request, user)
            return redirect("admin_dashboard")
        else:
            messages.error(request, "Invalid admin credentials.")
    return render(request, "dashboard/admin_login.html")

@login_required
def admin_logout(request):
    logout(request)
    return redirect("main")

from django.db.models import Avg, Count
from .models import Student, Course, Question, TestResult


@login_required
def admin_dashboard(request):

    total_students = Student.objects.count()
    total_courses = Course.objects.count()
    total_questions = Question.objects.count()
    total_predictions = TestResult.objects.count()

    # Average accuracy (overall average score)
    avg_score = TestResult.objects.aggregate(avg=Avg("score_percentage"))["avg"]
    model_accuracy = round(avg_score, 2) if avg_score else 0

    # Category Count
    poor = 0
    intermediate = 0
    brilliant = 0

    for student in Student.objects.all():
        results = TestResult.objects.filter(test__student=student)
        if results.exists():
            avg = sum([r.score_percentage for r in results]) / results.count()
            if avg < 40:
                poor += 1
            elif avg < 70:
                intermediate += 1
            else:
                brilliant += 1

    # Graph Data
    graph_labels = ["Poor", "Intermediate", "Brilliant"]
    graph_data = [poor, intermediate, brilliant]

    # Recent Results
    recent_results = TestResult.objects.select_related(
        "test__student", "test__course"
    ).order_by("-submitted_at")[:5]

    context = {
        "total_students": total_students,
        "total_courses": total_courses,
        "total_questions": total_questions,
        "total_predictions": total_predictions,
        "model_accuracy": model_accuracy,
        "graph_labels": graph_labels,
        "graph_data": graph_data,
        "recent_results": recent_results,
    }

    return render(request, "dashboard/admin_dashboard.html", context)

# =========================
# STUDENT AUTH
# =========================
def student_login(request):
    if request.method == "POST":
        roll_number = request.POST.get("roll_number")
        password = request.POST.get("password")
        user = authenticate(request, username=roll_number, password=password)
        if user and not user.is_superuser:
            login(request, user)
            return redirect("student_dashboard")
        else:
            messages.error(request, "Invalid roll number or password.")
    return render(request, "student/student_login.html")

@login_required
def student_logout(request):
    logout(request)
    return redirect("main")

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from .models import Student, Test, TestResult


@login_required
def student_dashboard(request):

    student = None
    tests_taken = 0
    average_score = 0
    labels = []
    scores = []

    try:
        # Get logged in student
        student = Student.objects.get(roll_number=request.user.username)

        # Total Tests Taken
        tests_taken = Test.objects.filter(student=student).count()

        # Average Score
        avg_data = TestResult.objects.filter(
            test__student=student
        ).aggregate(avg=Avg("score_percentage"))

        average_score = round(avg_data["avg"], 2) if avg_data["avg"] else 0

        # Graph Data
        results = TestResult.objects.filter(
            test__student=student
        ).order_by("submitted_at")

        labels = [result.test.course.course_name for result in results]
        scores = [result.score_percentage for result in results]

    except Student.DoesNotExist:
        pass  # Keep default values

    return render(request, "student/student_dashboard.html", {
        "student": student,              # 🔥 IMPORTANT
        "tests_taken": tests_taken,
        "average_score": average_score,
        "labels": labels,
        "scores": scores,
    })

# =========================
# STUDENT TAKE TEST
@login_required
def student_take_test(request):
    student = Student.objects.get(roll_number=request.user.username)

    # GET + POST course_id handle
    course_id = request.GET.get("course_id") or request.POST.get("course_id")

    attempted_courses = Test.objects.filter(
        student=student
    ).values_list("course_id", flat=True)

    # If no course selected → show courses
    if not course_id:
        courses = Course.objects.all()
        return render(request, "student/student_take_test.html", {
            "courses": courses,
            "attempted_courses": attempted_courses
        })

    course = get_object_or_404(Course, id=course_id)

    # Prevent multiple attempts
    if course.id in attempted_courses:
        messages.error(request, "You can attempt this test only once.")
        return redirect("student_take_test")

    # ----------------------
    # GET → Generate Questions
    # ----------------------
    if request.method == "GET":
        all_questions = list(course.questions.all())
        question_limit = min(course.num_questions, len(all_questions))
        questions = random.sample(all_questions, question_limit)

        request.session["question_ids"] = [q.id for q in questions]

        return render(request, "student/student_take_test.html", {
            "course": course,
            "questions": questions,
            "attempted_courses": attempted_courses
        })

    # ----------------------
    # POST → Calculate Result
    # ----------------------
    if request.method == "POST":

        question_ids = request.session.get("question_ids", [])
        questions = Question.objects.filter(id__in=question_ids)

        test = Test.objects.create(student=student, course=course)

        score = 0
        total = questions.count()

        for question in questions:
            selected_option_id = request.POST.get(str(question.id))

            if selected_option_id:
                try:
                    option = Option.objects.get(id=selected_option_id)

                    StudentAnswer.objects.create(
                        test=test,
                        question=question,
                        selected_option=option
                    )

                    if option.is_correct:
                        score += 1

                except Option.DoesNotExist:
                    continue

        # Calculate Percentage
        result_percentage = (score / total) * 100 if total > 0 else 0
        result_percentage = round(result_percentage, 2)

        # Category Logic (IMPORTANT)
        if result_percentage >= 70:
            category = "Brilliant"
        elif result_percentage >= 40:
            category = "Intermediate"
        else:
            category = "Poor"

        # Save Result
        TestResult.objects.create(
            test=test,
            total_questions=total,
            correct_answers=score,
            score_percentage=result_percentage
        )

        # Mark test completed
        test.completed = True
        test.save()

        # Email Poor Performers
        if result_percentage < 40 and student.email:
            send_mail(
                subject=f"Your performance in {course.course_name}",
                message=(
                    f"Hello {student.first_name},\n\n"
                    f"You scored {score}/{total} ({result_percentage}%) in {course.course_name}.\n"
                    f"Please focus and improve next time.\n\n"
                    f"Regards,\nAdmin"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student.email],
                fail_silently=True
            )

        # Clear session
        request.session.pop("question_ids", None)

        return render(request, "student/test_result.html", {
            "course": course,
            "score": score,
            "total": total,
            "score_percentage": result_percentage,
            "category": category
        })



@login_required
def admin_student_performance(request):
    # Get all courses
    courses = Course.objects.all()
    
    # Check if a course filter is applied
    course_id = request.GET.get('course_id')
    selected_course = None
    if course_id:
        selected_course = get_object_or_404(Course, id=course_id)
        students = Student.objects.filter(test__course=selected_course).distinct()
    else:
        students = Student.objects.all()

    total_students = students.count()

    # Initialize counters
    poor_students = []
    intermediate_students = []
    brilliant_students = []

    poor_count = 0
    intermediate_count = 0
    brilliant_count = 0

    total_tests = 0
    total_score = 0

    for student in students:
        # Filter results by selected course if applied
        if selected_course:
            results = TestResult.objects.filter(test__student=student, test__course=selected_course)
        else:
            results = TestResult.objects.filter(test__student=student)

        if not results.exists():
            continue

        avg_score = sum([r.score_percentage for r in results]) / results.count()
        total_tests += results.count()
        total_score += sum([r.score_percentage for r in results])

        # Categorize
        if avg_score < 40:
            poor_students.append(student)
            poor_count += 1

            # Send email if needed
            if student.email:
                try:
                    send_mail(
                        subject="Improve Your Performance",
                        message=f"Hello {student.first_name},\n\nYou scored below 40% in your tests. Please focus and improve next time.",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[student.email],
                        fail_silently=True
                    )
                except Exception as e:
                    print(f"Email send failed for {student.email}: {e}")

        elif 40 <= avg_score < 70:
            intermediate_students.append(student)
            intermediate_count += 1
        else:
            brilliant_students.append(student)
            brilliant_count += 1

    # Calculate average performance percentage
    average_percentage = round(total_score / total_tests, 2) if total_tests > 0 else 0

    context = {
        "courses": courses,
        "selected_course": selected_course,
        "total_students": total_students,
        "total_tests": total_tests,
        "average_percentage": average_percentage,
        "poor_students": poor_students,
        "intermediate_students": intermediate_students,
        "brilliant_students": brilliant_students,
        "poor_count": poor_count,
        "intermediate_count": intermediate_count,
        "brilliant_count": brilliant_count
    }

    return render(request, "dashboard/performance_dashboard.html", context)
# <-- NEW: Student Performance Detail
# Student Performance Detail
@login_required
def student_performance_detail(request, id):
    student = get_object_or_404(Student, id=id)

    # Get all test results of the student
    test_results = TestResult.objects.filter(
        test__student=student
    ).select_related('test', 'test__course').order_by('-test__id')

    total_tests = test_results.count()

    if total_tests > 0:
        scores = [result.score_percentage for result in test_results]

        avg_score = sum(scores) / total_tests
        highest_score = max(scores)
        lowest_score = min(scores)

        # Category calculation
        if avg_score < 40:
            category = "Poor"
        elif 40 <= avg_score < 70:
            category = "Intermediate"
        else:
            category = "Brilliant"
    else:
        avg_score = 0
        highest_score = 0
        lowest_score = 0
        category = None

    context = {
        "student": student,
        "test_results": test_results,
        "total_tests": total_tests,
        "avg_score": avg_score,
        "highest_score": highest_score,
        "lowest_score": lowest_score,
        "category": category,
    }

    return render(request, "dashboard/student_performance_detail.html", context)

# =========================
# STUDENTS MANAGEMENT
# =========================
@login_required
def manage_students(request):
    students = Student.objects.all()
    return render(request, "dashboard/manage_students.html", {"students": students})

@login_required
def add_student(request):
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save()
            username = student.roll_number
            raw_password = student.password or student.roll_number
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(username=username, password=raw_password)
                user.save()
            messages.success(request, "Student added successfully.")
            return redirect("manage_students")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = StudentForm()
    return render(request, "dashboard/add_student.html", {"form": form})

@login_required
def edit_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    old_roll = student.roll_number
    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            try:
                with transaction.atomic():
                    student = form.save()
                    try:
                        user = User.objects.get(username=old_roll)
                    except User.DoesNotExist:
                        user = None
                    if user:
                        if student.roll_number != old_roll:
                            if User.objects.filter(username=student.roll_number).exclude(pk=user.pk).exists():
                                messages.error(request, "Roll number already used by another account.")
                                return redirect("edit_student", student_id=student.id)
                            user.username = student.roll_number
                        if student.password:
                            user.set_password(student.password)
                        user.save()
                        update_session_auth_hash(request, user)
                messages.success(request, "Student updated successfully.")
                return redirect("manage_students")
            except Exception as e:
                messages.error(request, f"Something went wrong: {e}")
                return redirect("edit_student", student_id=student.id)
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = StudentForm(instance=student)
    return render(request, "dashboard/edit_student.html", {"form": form, "student": student})

@login_required
def delete_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    try:
        user = User.objects.get(username=student.roll_number)
        user.delete()
    except User.DoesNotExist:
        pass
    student.delete()
    messages.success(request, "Student deleted successfully.")
    return redirect("manage_students")

# =========================
# COURSES MANAGEMENT
# =========================
@login_required
def manage_courses(request):

    if request.method == "POST":
        course_name = request.POST.get("title")
        test_duration = request.POST.get("duration_mins")
        num_questions = request.POST.get("num_questions")
        description = request.POST.get("description")
        image = request.FILES.get("image")

        if not num_questions:
            num_questions = 15

        Course.objects.create(
            course_name=course_name,
            test_duration=test_duration,
            num_questions=num_questions,
            description=description,
            image=image,
            created_by=request.user
        )

        messages.success(request, "Course Added Successfully!")
        return redirect("manage_courses")

    courses = Course.objects.all()
    return render(request, "dashboard/manage_courses.html", {"courses": courses})

@login_required
def delete_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    course.delete()
    messages.success(request, "Course deleted successfully.")
    return redirect("manage_courses")

# =========================
# QUESTIONS MANAGEMENT
# =========================
@login_required
def add_question(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    current_count = course.questions.count()
    max_limit = course.num_questions
    if current_count >= max_limit:
        messages.error(request, f"Only {max_limit} questions allowed.")
        return redirect("manage_courses")
    if request.method == "POST":
        question = Question.objects.create(course=course, question_text=request.POST.get("question"))
        correct_option = request.POST.get("correct_option")
        for i in range(1, 5):
            Option.objects.create(
                question=question,
                option_text=request.POST.get(f"option{i}"),
                is_correct=(correct_option == str(i))
            )
        messages.success(request, "Question added successfully.")
        return redirect("add_question", course_id=course.id)
    return render(request, "dashboard/add_question.html", {
        "course": course,
        "questions": course.questions.all(),
        "remaining": max_limit - current_count
    })

@login_required
def view_questions(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    questions = course.questions.all()
    return render(request, "dashboard/view_questions.html", {"course": course, "questions": questions})

@login_required
def delete_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    course_id = question.course.id
    question.delete()
    messages.success(request, "Question deleted successfully.")
    return redirect("view_questions", course_id=course_id)

@login_required
def edit_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    options = list(question.options.all().order_by('id'))
    if request.method == "POST":
        question.question_text = request.POST.get("question")
        question.save()
        correct_option = request.POST.get("correct_option")
        new_options = [
            request.POST.get("option1"),
            request.POST.get("option2"),
            request.POST.get("option3"),
            request.POST.get("option4"),
        ]
        for index, opt in enumerate(options):
            opt.option_text = new_options[index]
            opt.is_correct = (str(index + 1) == str(correct_option))
            opt.save()
        messages.success(request, "Question updated successfully.")
        return redirect("view_questions", course_id=question.course.id)
    return render(request, "dashboard/edit_question.html", {"question": question, "options": options, "course": question.course})

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Student, TestResult


@login_required
def student_results(request):

    try:
        # Match Student roll_number with logged-in username
        student = Student.objects.get(roll_number=request.user.username)

        results = TestResult.objects.filter(
            test__student=student
        ).select_related("test", "test__course").order_by("-submitted_at")

    except Student.DoesNotExist:
        # If no student found, show empty page instead of 404
        student = None
        results = []

    return render(request, "student/student_results.html", {
        "student": student,
        "results": results
    })


def add_homework(request):
    if request.method == "POST":
        title = request.POST.get('title')
        description = request.POST.get('description')
        subject = request.POST.get('subject')
        due_date = request.POST.get('due_date')

        Homework.objects.create(
            title=title,
            description=description,
            subject=subject,
            due_date=due_date
        )

        messages.success(request, "Homework Added Successfully!")
        return redirect('add_homework')

    return render(request, 'add_homework.html')


def student_homework(request):
    homeworks = Homework.objects.all().order_by('-created_at')
    return render(request, 'student_homework.html', {'homeworks': homeworks})


def auto_manage_homework():

    now = timezone.now()

    homeworks = Homework.objects.all()

    for hw in homeworks:

        # Expire if past
        if hw.due_date < now and hw.status != "Expired":
            hw.status = "Expired"
            hw.save()

        # Reactivate if future date
        if hw.due_date >= now and hw.status != "Active":
            hw.status = "Active"
            hw.save()

        # Delete after 3 days from expiry
        if hw.due_date < now - timedelta(days=3):
            hw.delete()

@login_required
def add_homework(request):

    if not request.user.is_superuser:
        return redirect("student_dashboard")

    if request.method == "POST":
        Homework.objects.create(
            title=request.POST.get("title"),
            subject=request.POST.get("subject"),
            description=request.POST.get("description"),
            due_date=request.POST.get("due_date"),
            status="Active"
        )

        messages.success(request, "Homework Added Successfully!")
        return redirect("admin_homework_list")

    return render(request, "dashboard/add_homework.html")



@login_required
def student_homework(request):

    auto_manage_homework()

    try:
        student = Student.objects.get(
            roll_number=request.user.username
        )

        homeworks = Homework.objects.filter(
            due_date__gte=timezone.now()
        ).order_by("due_date")

        submitted_homeworks = Submission.objects.filter(
            student=student
        ).values_list("homework_id", flat=True)

    except Student.DoesNotExist:
        student = None
        homeworks = []
        submitted_homeworks = []

    return render(request, "student/student_homework.html", {
        "student": student,
        "homeworks": homeworks,
        "submitted_homeworks": submitted_homeworks
    })

@login_required
def submit_homework(request, hw_id):

    auto_manage_homework()

    homework = get_object_or_404(Homework, id=hw_id)

    try:
        student = Student.objects.get(
            roll_number=request.user.username
        )
    except Student.DoesNotExist:
        messages.error(request, "Student not found.")
        return redirect("student_homework")

    # Block expired
    if homework.due_date < timezone.now():
        messages.error(request, "Submission time expired.")
        return redirect("student_homework")

    # Prevent duplicate
    if Submission.objects.filter(
        student=student,
        homework=homework
    ).exists():
        messages.error(request, "Already submitted.")
        return redirect("student_homework")

    if request.method == "POST":
        screenshot = request.FILES.get("screenshot")

        Submission.objects.create(
            student=student,
            homework=homework,
            screenshot=screenshot
        )

        messages.success(request, "Homework Submitted Successfully!")
        return redirect("student_homework")

    return render(request, "student/submit_homework.html", {
        "homework": homework
    })

# ==============================
# ADMIN VIEW ALL HOMEWORKS
# ==============================
@login_required
def admin_homework_list(request):

    if not request.user.is_superuser:
        return redirect("student_dashboard")

    auto_manage_homework()

    homeworks = Homework.objects.all().order_by("-due_date")

    return render(request, "dashboard/admin_homework_list.html", {
        "homeworks": homeworks
    })


# ==============================
# EDIT HOMEWORK
# ==============================
@login_required
def edit_homework(request, hw_id):

    if not request.user.is_superuser:
        return redirect("student_dashboard")

    homework = get_object_or_404(Homework, id=hw_id)

    if request.method == "POST":
        homework.title = request.POST.get("title")
        homework.subject = request.POST.get("subject")
        homework.description = request.POST.get("description")
        homework.due_date = request.POST.get("due_date")
        homework.save()

        # Sync status
        auto_manage_homework()

        messages.success(request, "Homework Updated Successfully!")
        return redirect("admin_homework_list")

    return render(request, "dashboard/edit_homework.html", {
        "homework": homework
    })


# ==============================
# DELETE HOMEWORK
# ==============================
@login_required
def delete_homework(request, hw_id):

    homework = get_object_or_404(Homework, id=hw_id)

    homework.delete()
    messages.success(request, "Homework Deleted Successfully!")

    return redirect("admin_homework_list")




@login_required
def edit_submission(request, hw_id):

    auto_manage_homework()

    homework = get_object_or_404(Homework, id=hw_id)

    try:
        student = Student.objects.get(
            roll_number=request.user.username
        )
    except Student.DoesNotExist:
        return redirect("student_homework")

    submission = get_object_or_404(
        Submission,
        student=student,
        homework=homework
    )

    # Block editing if expired
    if homework.due_date < timezone.now():
        messages.error(request, "Submission time expired. Cannot edit.")
        return redirect("student_homework")

    if request.method == "POST":
        screenshot = request.FILES.get("screenshot")

        if screenshot:
            submission.screenshot = screenshot
            submission.save()

        messages.success(request, "Submission Updated Successfully!")
        return redirect("student_homework")

    return render(request, "student/edit_submission.html", {
        "homework": homework,
        "submission": submission
    })


@login_required
def admin_view_submissions(request):

    if not request.user.is_superuser:
        return redirect("student_dashboard")

    auto_manage_homework()

    submissions = Submission.objects.select_related(
        "student",
        "homework"
    ).order_by("-submitted_at")

    return render(request,
                  "dashboard/admin_view_submissions.html",
                  {"submissions": submissions})



@login_required
def delete_submission(request, sub_id):

    if not request.user.is_superuser:
        return redirect("student_dashboard")

    submission = get_object_or_404(Submission, id=sub_id)

    submission.delete()

    messages.success(request, "Submission Deleted Successfully!")
    return redirect("admin_view_submissions")