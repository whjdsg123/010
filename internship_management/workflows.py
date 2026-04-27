"""
实习就业管理系统 - 业务流程集成示例

本文件展示了各个模块之间的连接和自动触发流程：

1. 实习申请流程:
   - 学生申请岗位 → 自动计算匹配分数 → 通知学生和企业
   - 企业审核通过 → 创建实习协议 → 自动冻结补贴额度
   - 三方签署协议 → 创建实习进度 → 通知学生

2. 实习过程流程:
   - 学生提交报告 → 通知指导教师审核
   - 教师审核通过 → 通知学生

3. 报销流程:
   - 学生申请报销 → 检查预算额度
   - 审核通过 → 从冻结额度中扣除

4. 就业成果流程:
   - 学生提交就业记录 → 自动查重
   - 发现重复 → 通知学生和就业指导中心
   - 审核通过 → 归档入库

5. 预约流程:
   - 创建预约 → 发送通知和待办事项
   - 签到提醒 → 自动发送通知

"""

from django.utils import timezone
from django.db import transaction

from internships.services import InternshipService
from budget.services import BudgetService
from employment.services import EmploymentService
from notifications.services import NotificationService

from users.models import StudentProfile, TeacherProfile, EnterpriseProfile, User, Department, Major, Grade
from internships.models import InternshipPosition, InternshipApplication
from employment.models import EmploymentRecord
from booking.models import Room, Booking
from budget.models import BudgetAllocation, SubsidyStandard


def example_full_internship_flow():
    """
    完整的实习申请到补贴发放流程示例
    """
    print("=== 完整实习流程示例 ===")
    
    print("\n1. 企业发布实习岗位")
    enterprise_user = User.objects.create_user(
        username='enterprise_test',
        password='test123',
        role='ENTERPRISE',
        email='enterprise@test.com'
    )
    enterprise = EnterpriseProfile.objects.create(
        user=enterprise_user,
        enterprise_name='示例科技有限公司',
        industry='互联网'
    )
    
    position = InternshipPosition.objects.create(
        enterprise=enterprise,
        title='Python开发实习生',
        description='参与公司核心项目开发',
        requirements='熟悉Python、Django',
        internship_type='SUMMER',
        location='北京市朝阳区',
        subsidy_amount=150,
        positions_count=3,
        application_deadline=timezone.now().date() + timezone.timedelta(days=30),
        status='PUBLISHED',
        is_approved=True
    )
    print(f"   岗位创建成功: {position.title}")
    
    print("\n2. 学生信息准备")
    dept = Department.objects.create(name='计算机学院', code='CS')
    major = Major.objects.create(department=dept, name='软件工程', code='SE')
    grade = Grade.objects.create(year=2022, name='2022级')
    
    student_user = User.objects.create_user(
        username='student_test',
        password='test123',
        role='STUDENT',
        email='student@test.com',
        first_name='张',
        last_name='三'
    )
    student = StudentProfile.objects.create(
        user=student_user,
        student_id='2022001',
        major=major,
        grade=grade,
        skills='Python, Django, Web开发'
    )
    print(f"   学生创建成功: {student.user.get_full_name()}")
    
    print("\n3. 学生申请实习岗位（自动计算匹配分数+发送通知）")
    application = InternshipService.create_application(
        student=student,
        position=position,
        cover_letter='我对这个岗位非常感兴趣...'
    )
    print(f"   申请创建成功, 匹配分数: {application.match_score}")
    print(f"   通知已发送给: 学生和企业")
    
    print("\n4. 企业审核通过（创建协议）")
    application = InternshipService.update_application_status(
        application=application,
        new_status='ACCEPTED',
        comment='恭喜，您已被录用！'
    )
    print(f"   申请状态更新为: {application.get_status_display()}")
    print(f"   实习协议已自动创建")
    
    print("\n5. 配置预算和补贴标准")
    standard = SubsidyStandard.objects.create(
        name='计算机学院暑期实习补贴标准',
        daily_amount=150,
        weekly_amount=1050,
        monthly_amount=4500,
        total_max_amount=13500,
        max_days=90,
        is_active=True
    )
    standard.majors.add(major)
    standard.grades.add(grade)
    
    budget = BudgetAllocation.objects.create(
        academic_year='2026',
        major=major,
        total_budget=500000,
        allocated_amount=0,
        frozen_amount=0,
        paid_amount=0,
        is_approved=True
    )
    print(f"   预算分配创建成功, 总预算: {budget.total_budget}")
    
    print("\n6. 三方签署协议（自动冻结补贴+创建实习进度）")
    agreement = application.agreement
    agreement.subsidy_amount = 150
    agreement.save()
    
    agreement = InternshipService.sign_agreement(agreement, 'student')
    agreement = InternshipService.sign_agreement(agreement, 'enterprise')
    agreement = InternshipService.sign_agreement(agreement, 'school')
    print(f"   协议签署状态: {agreement.is_signed}")
    print(f"   实习进度已创建")
    print(f"   补贴额度已自动冻结")
    
    frozen = agreement.frozen_subsidy
    if frozen:
        print(f"   冻结金额: {frozen.frozen_amount}")
        print(f"   剩余额度: {frozen.remaining_amount}")
    
    print("\n7. 学生申请报销")
    progress = agreement.progress
    
    reimbursement = BudgetService.create_reimbursement(
        student=student,
        frozen_subsidy=frozen,
        progress=progress,
        start_date=timezone.now().date() - timezone.timedelta(days=7),
        end_date=timezone.now().date(),
        days_count=5,
        daily_amount=150,
        requested_amount=750,
        title='第一周实习补贴报销'
    )
    print(f"   报销申请创建成功, 金额: {reimbursement.requested_amount}")
    
    print("\n8. 提交报销申请")
    reimbursement = BudgetService.submit_reimbursement(reimbursement)
    print(f"   报销申请已提交, 状态: {reimbursement.get_status_display()}")
    print(f"   通知已发送给学生")
    
    print("\n9. 教师审核报销")
    teacher_user = User.objects.create_user(
        username='teacher_test',
        password='test123',
        role='TEACHER',
        email='teacher@test.com'
    )
    teacher = TeacherProfile.objects.create(
        user=teacher_user,
        teacher_id='T001',
        department=dept
    )
    
    reimbursement = BudgetService.review_reimbursement(
        reimbursement=reimbursement,
        reviewer=teacher,
        status='APPROVED',
        comment='审核通过'
    )
    print(f"   报销审核通过, 状态: {reimbursement.get_status_display()}")
    
    frozen.refresh_from_db()
    print(f"   冻结记录已使用金额: {frozen.used_amount}")
    print(f"   冻结记录剩余金额: {frozen.remaining_amount}")
    
    budget.refresh_from_db()
    print(f"   预算已支付金额: {budget.paid_amount}")
    
    print("\n=== 实习流程示例完成 ===")
    
    return True


def example_employment_flow():
    """
    就业成果认领与审核流程示例
    """
    print("\n=== 就业成果流程示例 ===")
    
    print("\n1. 准备学生和基础数据")
    try:
        student = StudentProfile.objects.get(student_id='2022001')
    except StudentProfile.DoesNotExist:
        dept = Department.objects.create(name='计算机学院', code='CS')
        major = Major.objects.create(department=dept, name='软件工程', code='SE')
        grade = Grade.objects.create(year=2022, name='2022级')
        
        student_user = User.objects.create_user(
            username='student_emp',
            password='test123',
            role='STUDENT',
            email='student_emp@test.com',
            first_name='李',
            last_name='四'
        )
        student = StudentProfile.objects.create(
            user=student_user,
            student_id='2022002',
            major=major,
            grade=grade
        )
    print(f"   学生: {student.user.get_full_name()}")
    
    print("\n2. 学生提交就业成果（自动查重）")
    record = EmploymentService.create_employment_record(
        student=student,
        employment_type='FULL_TIME',
        company_name='字节跳动',
        position='后端开发工程师',
        company_address='北京市海淀区',
        company_industry='互联网',
        salary='25-35K',
        start_date=timezone.now().date(),
        contact_phone='13800138000'
    )
    print(f"   就业记录创建成功: {record.company_name} - {record.position}")
    
    print("\n3. 提交就业成果（触发自动查重）")
    record = EmploymentService.submit_employment_record(record)
    print(f"   就业记录已提交, 状态: {record.get_status_display()}")
    
    if record.is_duplicate:
        print(f"   检测到疑似重复记录!")
        print(f"   通知已发送给学生和就业指导中心")
    else:
        print(f"   未检测到重复, 状态: 待审核")
        print(f"   通知已发送给学生")
    
    print("\n4. 就业指导中心审核")
    career_user = User.objects.create_user(
        username='career_center',
        password='test123',
        role='CAREER_CENTER',
        email='career@test.com'
    )
    career_teacher = TeacherProfile.objects.create(
        user=career_user,
        teacher_id='C001',
        department=student.major.department
    )
    
    record = EmploymentService.review_employment_record(
        record=record,
        reviewer=career_teacher,
        status='APPROVED',
        comment='审核通过，就业信息真实有效'
    )
    print(f"   就业记录审核通过, 状态: {record.get_status_display()}")
    print(f"   就业档案已自动创建")
    print(f"   通知已发送给学生")
    
    print("\n=== 就业成果流程示例完成 ===")
    return True


def example_booking_flow():
    """
    房间预约流程示例
    """
    print("\n=== 房间预约流程示例 ===")
    
    print("\n1. 创建房间")
    dept = Department.objects.create(name='计算机学院', code='CS')
    major = Major.objects.create(department=dept, name='软件工程', code='SE')
    grade = Grade.objects.create(year=2022, name='2022级')
    
    room = Room.objects.create(
        name='面试间A101',
        code='INT-A101',
        room_type='INTERVIEW',
        location='教学楼1层',
        capacity=4,
        min_booking_hours=0.5,
        max_booking_hours=4.0,
        advance_booking_days=7,
        is_active=True,
        status='AVAILABLE'
    )
    room.allowed_grades.add(grade)
    print(f"   房间创建成功: {room.name}")
    
    print("\n2. 学生预约房间")
    try:
        student = StudentProfile.objects.get(student_id='2022001')
    except StudentProfile.DoesNotExist:
        student_user = User.objects.create_user(
            username='student_booking',
            password='test123',
            role='STUDENT',
            email='student_booking@test.com'
        )
        student = StudentProfile.objects.create(
            user=student_user,
            student_id='2022003',
            major=major,
            grade=grade
        )
    
    booking = Booking.objects.create(
        user=student.user,
        student=student,
        room=room,
        booking_date=timezone.now().date() + timezone.timedelta(days=1),
        start_time='10:00',
        end_time='11:00',
        duration_hours=1.0,
        purpose='模拟面试练习',
        participants=1,
        status='PENDING'
    )
    print(f"   预约创建成功: {booking.purpose}")
    
    print("\n3. 预约确认（发送通知）")
    booking.status = 'CONFIRMED'
    booking.save()
    
    NotificationService.notify_booking_created(booking)
    print(f"   预约已确认, 通知已发送")
    
    print("\n=== 房间预约流程示例完成 ===")
    return True


def run_all_examples():
    """运行所有流程示例"""
    print("=" * 60)
    print("实习就业管理系统 - 业务流程示例")
    print("=" * 60)
    
    try:
        example_full_internship_flow()
    except Exception as e:
        print(f"实习流程示例出错: {e}")
        import traceback
        traceback.print_exc()
    
    try:
        example_employment_flow()
    except Exception as e:
        print(f"就业流程示例出错: {e}")
        import traceback
        traceback.print_exc()
    
    try:
        example_booking_flow()
    except Exception as e:
        print(f"预约流程示例出错: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("所有流程示例运行完成")
    print("=" * 60)


if __name__ == '__main__':
    import os
    import django
    
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'internship_management.settings')
    django.setup()
    
    run_all_examples()
