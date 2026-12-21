"""Signals to automatically create role-specific profiles on user registration."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CompanyProfile, JobSeekerProfile, User


@receiver(post_save, sender=User)
def create_role_profile(sender, instance, created, **kwargs):
    """Ensure every Job Seeker or Recruiter automatically gets a profile row."""
    if not created:
        return
    if instance.role == User.Role.JOB_SEEKER:
        JobSeekerProfile.objects.get_or_create(user=instance)
    elif instance.role == User.Role.RECRUITER:
        CompanyProfile.objects.get_or_create(
            user=instance,
            defaults={"company_name": f"{instance.display_name} Company"},
        )
