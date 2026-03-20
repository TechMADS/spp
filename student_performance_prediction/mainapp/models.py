from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


# ================================
# Admin Profile
# ================================
class AdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    phone = models.CharField(max_length=15)
    role = models.CharField(max_length=50)

    profile_image = models.ImageField(
        upload_to='admin_profiles/',
        blank=True,
        null=True
    )

    date_of_birth = models.DateField(blank=True, null=True)
    bio = models.TextField(blank=True, null=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"


# ================================
# Student Model
# ================================
class Student(models.Model):

    # Personal Info
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)

    gender_choices = (
        ('Male','Male'),
        ('Female','Female'),
        ('Other','Other')
    )
    gender = models.CharField(max_length=10, choices=gender_choices, blank=True, null=True)

    # Academic Info
    level_choices = (
        ('UG','UG'),
        ('PG','PG')
    )
    level = models.CharField(max_length=5, choices=level_choices, default='UG')
    department = models.CharField(max_length=50, blank=True, null=True)
    section = models.CharField(max_length=10, blank=True, null=True)
    roll_number = models.CharField(max_length=20, unique=True)
    admission_date = models.DateField(auto_now_add=True)

    # Authentication
    password = models.CharField(max_length=128, blank=True, null=True)

    # Profile
    profile_image = models.ImageField(upload_to='student_profiles/', blank=True, null=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} ({self.roll_number})"


# ================================
# Course Model
# ================================
class Course(models.Model):
    course_name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    test_duration = models.IntegerField()
    image = models.ImageField(upload_to='course_images/')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    num_questions = models.IntegerField(default=15)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.course_name


# ================================
# Question Model
# ================================
class Question(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()

    def __str__(self):
        return f"{self.course.course_name} - Question"


# ================================
# Option Model (4 options per question)
# ================================
class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    option_text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.option_text


# ================================
# Test Model (When student starts test)
# ================================
class Test(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.roll_number} - {self.course.course_name}"


# ================================
# Student Answer Model
# ================================
class StudentAnswer(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.test.student.roll_number} - Answer"


# ================================
# Test Result Model
# ================================
class TestResult(models.Model):
    test = models.OneToOneField(Test, on_delete=models.CASCADE)
    total_questions = models.IntegerField()
    correct_answers = models.IntegerField()
    score_percentage = models.FloatField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.test.student.roll_number} - {self.score_percentage}%"




class Homework(models.Model):

    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Expired', 'Expired'),
    )

    title = models.CharField(max_length=200)
    subject = models.CharField(max_length=100)
    description = models.TextField()
    due_date = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    created_at = models.DateTimeField(auto_now_add=True)

    def check_expiry(self):
        if self.due_date < timezone.now():
            self.status = "Expired"
            self.save()

    def __str__(self):
        return self.title


class Submission(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="submissions"
    )

    homework = models.ForeignKey(
        Homework,
        on_delete=models.CASCADE,
        related_name="submissions"
    )

    screenshot = models.ImageField(upload_to='submissions/')

    submitted_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(max_length=20, default="Submitted")

    def __str__(self):
        return f"{self.student.roll_number} - {self.homework.title}"