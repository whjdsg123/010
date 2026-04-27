from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SubsidyStandardViewSet, BudgetAllocationViewSet, SubsidyFrozenViewSet,
    ReimbursementApplicationViewSet, PaymentRecordViewSet, BudgetTransactionViewSet
)

router = DefaultRouter()
router.register(r'standards', SubsidyStandardViewSet, basename='standard')
router.register(r'allocations', BudgetAllocationViewSet, basename='allocation')
router.register(r'frozen', SubsidyFrozenViewSet, basename='frozen')
router.register(r'reimbursements', ReimbursementApplicationViewSet, basename='reimbursement')
router.register(r'payments', PaymentRecordViewSet, basename='payment')
router.register(r'transactions', BudgetTransactionViewSet, basename='transaction')

urlpatterns = [
    path('', include(router.urls)),
]
