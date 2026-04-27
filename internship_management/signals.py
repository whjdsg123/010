from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from django.conf import settings

from internships.models import InternshipApplication, InternshipAgreement, InternshipReport
from internships.services import InternshipService
from budget.models import ReimbursementApplication
from budget.services import BudgetService
from employment.models import EmploymentRecord
from employment.services import EmploymentService
from booking.models import Booking
from notifications.services import NotificationService
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=InternshipApplication)
def on_application_saved(sender, instance, created, **kwargs):
    if created:
        logger.info(f'New internship application created: {instance.id}')
    else:
        pass


@receiver(post_save, sender=InternshipAgreement)
def on_agreement_saved(sender, instance, created, **kwargs):
    if created:
        logger.info(f'New internship agreement created: {instance.agreement_number}')
    else:
        if instance.is_signed and not hasattr(instance, 'progress'):
            try:
                InternshipService.create_progress_from_agreement(instance)
                logger.info(f'Progress created for agreement: {instance.agreement_number}')
            except Exception as e:
                logger.error(f'Failed to create progress for agreement {instance.id}: {e}')
            
            try:
                BudgetService.freeze_subsidy_for_agreement(instance)
                logger.info(f'Subsidy frozen for agreement: {instance.agreement_number}')
            except Exception as e:
                logger.error(f'Failed to freeze subsidy for agreement {instance.id}: {e}')


@receiver(post_save, sender=InternshipReport)
def on_report_saved(sender, instance, created, **kwargs):
    if created:
        logger.info(f'New internship report created: {instance.id}')


@receiver(post_save, sender=EmploymentRecord)
def on_employment_record_saved(sender, instance, created, **kwargs):
    if created:
        logger.info(f'New employment record created: {instance.id}')


@receiver(post_save, sender=Booking)
def on_booking_saved(sender, instance, created, **kwargs):
    if created:
        try:
            NotificationService.notify_booking_created(instance)
            logger.info(f'Notification sent for booking: {instance.id}')
        except Exception as e:
            logger.error(f'Failed to send notification for booking {instance.id}: {e}')
