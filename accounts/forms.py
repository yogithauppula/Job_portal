"""Forms for authentication, registration, and profile management."""
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm

from .models import CompanyProfile, JobSeekerProfile, User
from .validators import validate_pdf_file


class BaseStyledFormMixin:
    """Apply consistent CSS classes to form widgets cleanly."""

    def _apply_styling(self):
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-checkbox")
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", "form-control form-select")
            elif isinstance(widget, forms.FileInput):
                widget.attrs.setdefault("class", "form-file-input")
            else:
                widget.attrs.setdefault("class", "form-control")


class BaseRegistrationForm(BaseStyledFormMixin, UserCreationForm):
    """Shared registration fields and validation for both public roles."""

    first_name = forms.CharField(max_length=80, required=True, label="First Name")
    last_name = forms.CharField(max_length=80, required=True, label="Last Name")
    email = forms.EmailField(required=True, label="Email Address")
    phone = forms.CharField(max_length=20, required=False, label="Phone Number")

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.setdefault("placeholder", "Choose a username")
        self.fields["first_name"].widget.attrs.setdefault("placeholder", "First name")
        self.fields["last_name"].widget.attrs.setdefault("placeholder", "Last name")
        self.fields["email"].widget.attrs.setdefault("placeholder", "you@example.com")
        self.fields["phone"].widget.attrs.setdefault("placeholder", "+1 555 234 5678")
        self.fields["password1"].widget.attrs.setdefault("placeholder", "Minimum 8 characters")
        self.fields["password2"].widget.attrs.setdefault("placeholder", "Re-enter password")
        self._apply_styling()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email


class JobSeekerRegistrationForm(BaseRegistrationForm):
    """Registration form that assigns the Job Seeker role."""

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = User.Role.JOB_SEEKER
        if commit:
            user.save()
        return user


class RecruiterRegistrationForm(BaseRegistrationForm):
    """Registration form that assigns the Recruiter role and sets initial company name."""

    company_name = forms.CharField(
        max_length=160,
        required=True,
        label="Company Name",
        widget=forms.TextInput(attrs={"placeholder": "e.g., Horizon Tech Solutions"}),
    )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = User.Role.RECRUITER
        if commit:
            user.save()
            # Signal already created CompanyProfile; update its company name
            CompanyProfile.objects.update_or_create(
                user=user,
                defaults={"company_name": self.cleaned_data["company_name"].strip()},
            )
        return user


class LoginForm(BaseStyledFormMixin, forms.Form):
    """Login form supporting either username or email address."""

    identifier = forms.CharField(
        label="Username or Email",
        widget=forms.TextInput(
            attrs={"placeholder": "Enter your username or email", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"placeholder": "Enter your password"}),
    )
    remember_me = forms.BooleanField(required=False, initial=True, label="Keep me signed in")

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)
        self._apply_styling()

    def clean(self):
        cleaned = super().clean()
        identifier = (cleaned.get("identifier") or "").strip()
        password = cleaned.get("password") or ""

        if not identifier or not password:
            return cleaned

        username = identifier
        if "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                username = matched_user.username

        user = authenticate(self.request, username=username, password=password)
        if user is None:
            raise forms.ValidationError("Invalid username/email or password.")
        if not user.is_active:
            raise forms.ValidationError("This account has been deactivated. Contact an administrator.")

        self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache


class UserBasicInfoForm(BaseStyledFormMixin, forms.ModelForm):
    """Editable basic account fields shown alongside profile forms."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styling()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Another account is already using this email address.")
        return email


class JobSeekerProfileForm(BaseStyledFormMixin, forms.ModelForm):
    """Profile and PDF resume update form for Job Seekers."""

    class Meta:
        model = JobSeekerProfile
        fields = (
            "headline",
            "location",
            "experience_years",
            "education",
            "skills",
            "portfolio_url",
            "bio",
            "resume",
        )
        widgets = {
            "headline": forms.TextInput(attrs={"placeholder": "e.g., Full Stack Python & Django Developer"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g., Bengaluru, India / Remote"}),
            "education": forms.TextInput(attrs={"placeholder": "e.g., B.Tech in Computer Science"}),
            "skills": forms.TextInput(attrs={"placeholder": "Python, Django, MySQL, HTML, CSS, JavaScript"}),
            "portfolio_url": forms.URLInput(attrs={"placeholder": "https://yourportfolio.com"}),
            "bio": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Summarize your experience, key projects, and what roles excite you...",
                    "data-char-limit": "2000",
                }
            ),
            "resume": forms.FileInput(attrs={"accept": ".pdf,application/pdf"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styling()

    def clean_resume(self):
        resume = self.cleaned_data.get("resume")
        if resume and hasattr(resume, "read"):
            validate_pdf_file(resume)
        return resume


class CompanyProfileForm(BaseStyledFormMixin, forms.ModelForm):
    """Company profile form for Recruiters."""

    class Meta:
        model = CompanyProfile
        fields = ("company_name", "industry", "size", "location", "website", "description")
        widgets = {
            "company_name": forms.TextInput(attrs={"placeholder": "Company name"}),
            "industry": forms.TextInput(attrs={"placeholder": "e.g., Software & SaaS, FinTech, Healthcare"}),
            "location": forms.TextInput(attrs={"placeholder": "Headquarters city / country"}),
            "website": forms.URLInput(attrs={"placeholder": "https://company.com"}),
            "description": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Describe your mission, products, engineering culture, and benefits...",
                    "data-char-limit": "2500",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styling()
