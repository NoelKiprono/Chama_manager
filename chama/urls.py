from django.urls import path
from . import views

urlpatterns = [
    path("", views.chama_list, name="chama_list"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("chamas/create/", views.create_chama, name="create_chama"),
    path("chamas/<int:chama_id>/edit/", views.edit_chama, name="edit_chama"),

    path("chamas/<int:chama_id>/join/", views.join_chama, name="join_chama"),
    path("chamas/<int:chama_id>/", views.dashboard, name="dashboard"),
    path("chamas/<int:chama_id>/pay/", views.pay_contribution, name="pay_contribution"),
    path("chamas/<int:chama_id>/loans/", views.loans_view, name="loans"),
    path("chamas/<int:chama_id>/loans/<int:loan_id>/<str:action>/", views.decide_loan, name="decide_loan"),
    path("mpesa/callback/", views.mpesa_callback, name="mpesa_callback"),
    path("mpesa/status/<str:checkout_request_id>/", views.check_payment_status, name="check_payment_status"),
    path("chamas/<int:chama_id>/members/<int:member_id>/role/", views.update_member_role, name="update_member_role"),
    path("profile/", views.profile_view, name="profile"),
]