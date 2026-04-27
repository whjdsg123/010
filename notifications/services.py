from django.utils import timezone
from django.conf import settings
from django.db import transaction
from notifications.models import (
    Notification, UserNotification, TodoItem, NotificationTemplate, MessageLog
)
from users.models import User, StudentProfile, TeacherProfile, EnterpriseProfile
from django.core.mail import send_mail
from django.template import Template, Context
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    @staticmethod
    def create_notification(
        title,
        content,
        notification_type='SYSTEM',
        priority='MEDIUM',
        channels=None,
        sender=None,
        action_url=None,
        action_text=None,
        related_model=None,
        related_id=None,
        extra_data=None,
        scheduled_send_time=None,
        expire_time=None,
        is_global=False
    ):
        if channels is None:
            channels = ['IN_APP']
        
        notification = Notification.objects.create(
            title=title,
            content=content,
            notification_type=notification_type,
            priority=priority,
            channels=channels,
            sender=sender,
            status='PENDING',
            scheduled_send_time=scheduled_send_time,
            expire_time=expire_time,
            action_url=action_url,
            action_text=action_text,
            related_model=related_model,
            related_id=related_id,
            extra_data=extra_data or {},
            is_global=is_global
        )
        
        return notification

    @staticmethod
    def send_to_users(notification, users, send_now=True):
        user_notifications = []
        for user in users:
            un, created = UserNotification.objects.get_or_create(
                notification=notification,
                user=user
            )
            user_notifications.append(un)
        
        if send_now:
            NotificationService._send_notification(notification)
        
        return user_notifications

    @staticmethod
    def _send_notification(notification):
        channels = notification.channels or []
        
        notification.status = 'SENT'
        notification.actual_send_time = timezone.now()
        notification.save()
        
        if 'IN_APP' in channels:
            NotificationService._send_in_app(notification)
        
        if 'EMAIL' in channels:
            NotificationService._send_email(notification)
        
        return True

    @staticmethod
    def _send_in_app(notification):
        user_notifications = UserNotification.objects.filter(notification=notification)
        for un in user_notifications:
            if 'IN_APP' not in un.channels_sent:
                un.channels_sent.append('IN_APP')
                un.save()
        
        MessageLog.objects.create(
            notification=notification,
            message_type='IN_APP',
            recipient='system',
            subject=notification.title,
            status='SUCCESS',
            sent_at=timezone.now()
        )
        
        return True

    @staticmethod
    def _send_email(notification):
        user_notifications = UserNotification.objects.filter(notification=notification)
        users = [un.user for un in user_notifications]
        
        recipient_emails = [user.email for user in users if user.email]
        
        if not recipient_emails:
            return False
        
        try:
            subject = notification.title
            message = notification.content
            from_email = settings.DEFAULT_FROM_EMAIL
            
            send_mail(
                subject,
                message,
                from_email,
                recipient_emails,
                fail_silently=True
            )
            
            for un in user_notifications:
                if 'EMAIL' not in un.channels_sent:
                    un.channels_sent.append('EMAIL')
                    un.email_sent_at = timezone.now()
                    un.save()
            
            MessageLog.objects.create(
                notification=notification,
                message_type='EMAIL',
                recipient=', '.join(recipient_emails),
                subject=subject,
                status='SUCCESS',
                sent_at=timezone.now()
            )
            
            return True
        except Exception as e:
            logger.error(f"发送邮件失败: {e}")
            MessageLog.objects.create(
                notification=notification,
                message_type='EMAIL',
                recipient=', '.join(recipient_emails),
                subject=notification.title,
                status='FAILED',
                error_message=str(e),
                sent_at=timezone.now()
            )
            return False

    @staticmethod
    def create_todo(
        user,
        title,
        description=None,
        category='OTHER',
        priority='MEDIUM',
        due_date=None,
        reminder_time=None,
        related_model=None,
        related_id=None,
        action_url=None,
        created_by=None,
        assigned_by=None,
        extra_data=None
    ):
        todo = TodoItem.objects.create(
            user=user,
            title=title,
            description=description,
            category=category,
            status='PENDING',
            priority=priority,
            due_date=due_date,
            reminder_time=reminder_time,
            related_model=related_model,
            related_id=related_id,
            action_url=action_url,
            created_by=created_by,
            assigned_by=assigned_by,
            extra_data=extra_data or {}
        )
        
        if reminder_time and reminder_time > timezone.now():
            pass
        
        return todo

    @staticmethod
    def notify_internship_application_submitted(application):
        student = application.student
        position = application.position
        enterprise = position.enterprise
        
        student_notification = NotificationService.create_notification(
            title='实习申请已提交',
            content=f'您已成功申请「{position.title}」岗位，请等待审核。匹配分数：{application.match_score:.1f}分',
            notification_type='INTERNSHIP',
            priority='MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/internships/applications/{application.id}',
            action_text='查看申请',
            related_model='InternshipApplication',
            related_id=application.id
        )
        NotificationService.send_to_users(student_notification, [student.user])
        
        enterprise_users = User.objects.filter(enterprise_profile=enterprise)
        if enterprise_users.exists():
            enterprise_notification = NotificationService.create_notification(
                title='收到新的实习申请',
                content=f'学生「{student.user.get_full_name()}」申请了「{position.title}」岗位，请及时处理。',
                notification_type='INTERNSHIP',
                priority='MEDIUM',
                channels=['IN_APP', 'EMAIL'],
                action_url=f'/internships/applications/{application.id}',
                action_text='处理申请',
                related_model='InternshipApplication',
                related_id=application.id
            )
            NotificationService.send_to_users(enterprise_notification, enterprise_users)

    @staticmethod
    def notify_internship_application_status_changed(application, old_status):
        student = application.student
        position = application.position
        
        status_messages = {
            'REVIEWING': '您的实习申请正在审核中',
            'INTERVIEW': '您的实习申请已进入面试环节',
            'ACCEPTED': '恭喜！您的实习申请已被录用',
            'REJECTED': '您的实习申请未通过，继续加油！',
            'WITHDRAWN': '您已撤回实习申请'
        }
        
        message = status_messages.get(application.status, f'您的实习申请状态已变更')
        
        notification = NotificationService.create_notification(
            title='实习申请状态更新',
            content=f'{message}。岗位：「{position.title}」',
            notification_type='INTERNSHIP',
            priority='HIGH' if application.status in ['ACCEPTED', 'REJECTED', 'INTERVIEW'] else 'MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/internships/applications/{application.id}',
            action_text='查看详情',
            related_model='InternshipApplication',
            related_id=application.id
        )
        NotificationService.send_to_users(notification, [student.user])
        
        if application.status == 'ACCEPTED':
            NotificationService.create_todo(
                user=student.user,
                title='签署实习协议',
                description=f'您已被「{position.title}」岗位录用，请及时签署实习协议。',
                category='AGREEMENT_SIGN',
                priority='HIGH',
                related_model='InternshipApplication',
                related_id=application.id,
                action_url=f'/internships/applications/{application.id}'
            )

    @staticmethod
    def notify_agreement_signed(agreement, sign_type):
        student = agreement.application.student
        position = agreement.application.position
        
        sign_messages = {
            'student': '您已签署实习协议',
            'enterprise': '企业方已签署实习协议',
            'school': '学校方已签署实习协议'
        }
        
        if agreement.is_signed:
            title = '实习协议已签署完成'
            content = f'「{position.title}」岗位的实习协议已三方签署完成，实习即将开始。'
            priority = 'HIGH'
            
            NotificationService.create_todo(
                user=student.user,
                title='开始实习准备',
                description=f'实习协议已签署，请准备开始实习。实习时间：{agreement.start_date} 至 {agreement.end_date}',
                category='OTHER',
                priority='MEDIUM',
                due_date=agreement.start_date,
                related_model='InternshipAgreement',
                related_id=agreement.id
            )
        else:
            title = '实习协议签署进度更新'
            content = f'{sign_messages.get(sign_type, "实习协议签署状态更新")}。'
            priority = 'MEDIUM'
        
        notification = NotificationService.create_notification(
            title=title,
            content=content,
            notification_type='AGREEMENT',
            priority=priority,
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/internships/agreements/{agreement.id}',
            action_text='查看协议',
            related_model='InternshipAgreement',
            related_id=agreement.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_report_submitted(report):
        progress = report.progress
        student = progress.agreement.application.student
        mentor = progress.agreement.mentor
        
        notification = NotificationService.create_notification(
            title=f'{report.get_report_type_display()}已提交',
            content=f'学生「{student.user.get_full_name()}」已提交{report.get_report_type_display()}：「{report.title}」',
            notification_type='REPORT',
            priority='MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/internships/reports/{report.id}',
            action_text='审核报告',
            related_model='InternshipReport',
            related_id=report.id
        )
        
        if mentor:
            NotificationService.send_to_users(notification, [mentor.user])
        
        student_notification = NotificationService.create_notification(
            title=f'{report.get_report_type_display()}提交成功',
            content=f'您的{report.get_report_type_display()}「{report.title}」已提交成功，请等待指导教师审核。',
            notification_type='REPORT',
            priority='LOW',
            channels=['IN_APP'],
            action_url=f'/internships/reports/{report.id}',
            action_text='查看报告',
            related_model='InternshipReport',
            related_id=report.id
        )
        NotificationService.send_to_users(student_notification, [student.user])

    @staticmethod
    def notify_report_reviewed(report):
        student = report.progress.agreement.application.student
        
        status_messages = {
            'APPROVED': '已通过审核',
            'NEEDS_REVISION': '需要修改',
            'REJECTED': '未通过审核'
        }
        
        message = status_messages.get(report.status, '审核完成')
        
        notification = NotificationService.create_notification(
            title=f'{report.get_report_type_display()}审核结果',
            content=f'您的{report.get_report_type_display()}「{report.title}」{message}。指导教师评语：{report.mentor_feedback or "无"}',
            notification_type='REPORT',
            priority='HIGH',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/internships/reports/{report.id}',
            action_text='查看详情',
            related_model='InternshipReport',
            related_id=report.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_report_reminder(progress, report_type, days_until_due):
        student = progress.agreement.application.student
        
        notification = NotificationService.create_notification(
            title=f'{dict(progress.agreement.application.position._meta.get_field("internship_type").choices).get(report_type, report_type)}提醒',
            content=f'您的{dict(progress.agreement.application.position._meta.get_field("internship_type").choices).get(report_type, report_type)}还有{days_until_due}天到期，请及时提交。',
            notification_type='TODOLIST',
            priority='HIGH' if days_until_due <= 1 else 'MEDIUM',
            channels=['IN_APP', 'EMAIL', 'SMS'],
            action_url='/internships/reports/',
            action_text='提交报告',
            related_model='InternshipProgress',
            related_id=progress.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_subsidy_frozen(frozen):
        student = frozen.student
        
        notification = NotificationService.create_notification(
            title='实习补贴已冻结',
            content=f'您的实习补贴已冻结，冻结金额：¥{frozen.frozen_amount}。剩余可用额度：¥{frozen.remaining_amount}',
            notification_type='BUDGET',
            priority='MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url='/budget/frozen/',
            action_text='查看补贴',
            related_model='SubsidyFrozen',
            related_id=frozen.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_reimbursement_submitted(reimbursement):
        student = reimbursement.student
        
        notification = NotificationService.create_notification(
            title='报销申请已提交',
            content=f'您的报销申请「{reimbursement.title}」已提交，申请金额：¥{reimbursement.requested_amount}。请等待审核。',
            notification_type='BUDGET',
            priority='MEDIUM',
            channels=['IN_APP'],
            action_url=f'/budget/reimbursements/{reimbursement.id}',
            action_text='查看申请',
            related_model='ReimbursementApplication',
            related_id=reimbursement.id
        )
        NotificationService.send_to_users(notification, [student.user])
        
        NotificationService.create_todo(
            user=student.user,
            title='报销申请已提交',
            description=f'报销申请「{reimbursement.title}」已提交，等待审核中。',
            category='PAYMENT',
            priority='MEDIUM',
            related_model='ReimbursementApplication',
            related_id=reimbursement.id
        )

    @staticmethod
    def notify_reimbursement_status_changed(reimbursement, old_status):
        student = reimbursement.student
        
        status_messages = {
            'APPROVED': '已通过审核，等待发放',
            'PAID': '已发放',
            'REJECTED': '未通过审核'
        }
        
        message = status_messages.get(reimbursement.status, '状态已更新')
        
        notification = NotificationService.create_notification(
            title='报销申请状态更新',
            content=f'您的报销申请「{reimbursement.title}」{message}。' + (f'发放金额：¥{reimbursement.paid_amount}' if reimbursement.status == 'PAID' else ''),
            notification_type='BUDGET',
            priority='HIGH' if reimbursement.status in ['PAID', 'REJECTED'] else 'MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/budget/reimbursements/{reimbursement.id}',
            action_text='查看详情',
            related_model='ReimbursementApplication',
            related_id=reimbursement.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_employment_record_submitted(record):
        student = record.student
        
        notification = NotificationService.create_notification(
            title='就业成果已提交',
            content=f'您的就业成果「{record.company_name} - {record.position}」已提交，正在进行自动查重，请等待审核。',
            notification_type='EMPLOYMENT',
            priority='MEDIUM',
            channels=['IN_APP'],
            action_url=f'/employment/records/{record.id}',
            action_text='查看详情',
            related_model='EmploymentRecord',
            related_id=record.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_employment_duplicate_detected(record, duplicate_records):
        student = record.student
        
        notification = NotificationService.create_notification(
            title='就业成果疑似重复',
            content=f'您提交的就业成果「{record.company_name} - {record.position}」系统检测到疑似重复记录，请确认或修改后重新提交。',
            notification_type='EMPLOYMENT',
            priority='HIGH',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/employment/records/{record.id}',
            action_text='处理重复',
            related_model='EmploymentRecord',
            related_id=record.id
        )
        NotificationService.send_to_users(notification, [student.user])
        
        career_users = User.objects.filter(role='CAREER_CENTER')
        if career_users.exists():
            admin_notification = NotificationService.create_notification(
                title='就业成果查重提醒',
                content=f'学生「{student.user.get_full_name()}」提交的就业成果检测到疑似重复，请及时处理。',
                notification_type='EMPLOYMENT',
                priority='MEDIUM',
                channels=['IN_APP', 'EMAIL'],
                action_url=f'/employment/records/{record.id}',
                action_text='处理审核',
                related_model='EmploymentRecord',
                related_id=record.id
            )
            NotificationService.send_to_users(admin_notification, career_users)

    @staticmethod
    def notify_employment_reviewed(record):
        student = record.student
        
        status_messages = {
            'APPROVED': '已通过审核并入库',
            'NEEDS_REVISION': '需要修改',
            'REJECTED': '未通过审核',
            'ARCHIVED': '已归档入库'
        }
        
        message = status_messages.get(record.status, '审核完成')
        
        notification = NotificationService.create_notification(
            title='就业成果审核结果',
            content=f'您提交的就业成果「{record.company_name} - {record.position}」{message}。{record.review_comment or ""}',
            notification_type='EMPLOYMENT',
            priority='HIGH',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/employment/records/{record.id}',
            action_text='查看详情',
            related_model='EmploymentRecord',
            related_id=record.id
        )
        NotificationService.send_to_users(notification, [student.user])

    @staticmethod
    def notify_booking_created(booking):
        user = booking.user
        room = booking.room
        
        notification = NotificationService.create_notification(
            title='预约成功',
            content=f'您已成功预约「{room.name}」，预约时间：{booking.booking_date} {booking.start_time} - {booking.end_time}。用途：{booking.purpose}',
            notification_type='BOOKING',
            priority='MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/booking/bookings/{booking.id}',
            action_text='查看预约',
            related_model='Booking',
            related_id=booking.id
        )
        NotificationService.send_to_users(notification, [user])
        
        NotificationService.create_todo(
            user=user,
            title=f'房间预约提醒 - {room.name}',
            description=f'预约时间：{booking.booking_date} {booking.start_time} - {booking.end_time}。请准时签到。',
            category='OTHER',
            priority='MEDIUM',
            due_date=booking.booking_date,
            related_model='Booking',
            related_id=booking.id,
            action_url=f'/booking/bookings/{booking.id}'
        )

    @staticmethod
    def notify_booking_status_changed(booking, old_status):
        user = booking.user
        room = booking.room
        
        status_messages = {
            'CONFIRMED': '已确认',
            'CANCELLED': '已取消',
            'NO_SHOW': '未使用'
        }
        
        message = status_messages.get(booking.status, '状态已更新')
        
        notification = NotificationService.create_notification(
            title='预约状态更新',
            content=f'您预约的「{room.name}」{message}。预约时间：{booking.booking_date} {booking.start_time} - {booking.end_time}',
            notification_type='BOOKING',
            priority='MEDIUM',
            channels=['IN_APP', 'EMAIL'],
            action_url=f'/booking/bookings/{booking.id}',
            action_text='查看详情',
            related_model='Booking',
            related_id=booking.id
        )
        NotificationService.send_to_users(notification, [user])

    @staticmethod
    def notify_check_in_reminder(booking, hours_until):
        user = booking.user
        room = booking.room
        
        notification = NotificationService.create_notification(
            title='签到提醒',
            content=f'您预约的「{room.name}」将在{hours_until}小时后开始，请准时签到。预约时间：{booking.booking_date} {booking.start_time} - {booking.end_time}',
            notification_type='BOOKING',
            priority='HIGH',
            channels=['IN_APP', 'EMAIL', 'SMS'],
            action_url=f'/booking/check-in/',
            action_text='立即签到',
            related_model='Booking',
            related_id=booking.id
        )
        NotificationService.send_to_users(notification, [user])

    @staticmethod
    def notify_job_fair(job_fair_info):
        pass
