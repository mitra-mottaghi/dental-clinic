import pytest

from accounts.models import User

# اجازه‌ی کار با دیتابیس تستی برای همه‌ی تست‌های این فایل
pytestmark = pytest.mark.django_db

PATIENTS_URL = "/api/patients/"
LOGIN_URL = "/api/auth/login/"

NEW_PATIENT = {
    "first_name": "علی",
    "last_name": "رضایی",
    "phone": "09121111111",
}


# --------------------------- ساخت بیمار جدید ---------------------------

def test_receptionist_creates_patient_with_phone_as_default_password(
    receptionist_client, api_client
):
    response = receptionist_client.post(PATIENTS_URL, NEW_PATIENT, format="json")

    assert response.status_code == 201
    # نام کاربری خودکار همان شماره‌ی تلفن است
    assert response.data["username"] == "09121111111"
    # رمز هیچ‌وقت توی جواب برنمی‌گردد
    assert "password" not in response.data

    user = User.objects.get(phone="09121111111")
    # نقش همیشه بیمار است
    assert user.role == User.Role.PATIENT
    # رمز نداده‌ایم، پس رمز اولیه همان شماره‌ی تلفن است
    assert user.check_password("09121111111")

    # و بیمار واقعاً می‌تواند با نام کاربری و رمز برابر با تلفن وارد شود
    login = api_client.post(
        LOGIN_URL, {"username": "09121111111", "password": "09121111111"}
    )
    assert login.status_code == 200
    assert "access" in login.data


def test_created_patient_with_password_can_login(receptionist_client, api_client):
    data = {**NEW_PATIENT, "password": "StrongPass123x"}
    assert receptionist_client.post(PATIENTS_URL, data, format="json").status_code == 201

    # بیمار با نام کاربری (همان تلفن) و رمزی که منشی گذاشت وارد می‌شود
    response = api_client.post(
        LOGIN_URL, {"username": "09121111111", "password": "StrongPass123x"}
    )
    assert response.status_code == 200
    assert "access" in response.data


def test_explicit_password_replaces_phone_password(receptionist_client, api_client):
    data = {**NEW_PATIENT, "password": "StrongPass123x"}
    receptionist_client.post(PATIENTS_URL, data, format="json")

    # وقتی منشی رمز داده، رمز «برابر تلفن» دیگر کار نمی‌کند
    response = api_client.post(
        LOGIN_URL, {"username": "09121111111", "password": "09121111111"}
    )
    assert response.status_code == 401


def test_duplicate_phone_is_rejected(receptionist_client):
    assert receptionist_client.post(PATIENTS_URL, NEW_PATIENT, format="json").status_code == 201

    # دومین بار با همان شماره باید رد شود و کاربر دوم ساخته نشود
    response = receptionist_client.post(PATIENTS_URL, NEW_PATIENT, format="json")
    assert response.status_code == 400
    assert User.objects.filter(phone="09121111111").count() == 1


def test_invalid_phone_is_rejected(receptionist_client):
    # شماره‌ای که حرف دارد معتبر نیست
    data = {**NEW_PATIENT, "phone": "0912abc1111"}
    assert receptionist_client.post(PATIENTS_URL, data, format="json").status_code == 400


def test_missing_last_name_is_rejected(receptionist_client):
    # نام خانوادگی برای بیمار جدید الزامی است
    data = {"first_name": "علی", "phone": "09121111111"}
    assert receptionist_client.post(PATIENTS_URL, data, format="json").status_code == 400


def test_weak_explicit_password_is_rejected(receptionist_client):
    # رمزی که منشی خودش می‌دهد همچنان چک قدرت می‌شود
    data = {**NEW_PATIENT, "password": "123"}
    assert receptionist_client.post(PATIENTS_URL, data, format="json").status_code == 400
    assert not User.objects.filter(phone="09121111111").exists()


# ----------------------------- دسترسی‌ها -----------------------------

def test_patient_cannot_use_patients_api(auth_client):
    # بیمار نباید لیست بیمارها را ببیند یا بیمار بسازد (۴۰۳)
    assert auth_client.get(PATIENTS_URL).status_code == 403
    assert auth_client.post(PATIENTS_URL, NEW_PATIENT, format="json").status_code == 403


def test_doctor_cannot_use_patients_api(doctor_client):
    assert doctor_client.get(PATIENTS_URL).status_code == 403


def test_anonymous_gets_401(api_client):
    assert api_client.get(PATIENTS_URL).status_code == 401


# ------------------------------ جستجو ------------------------------

def make_patient(username, first_name, last_name, phone):
    # کمکی: یک بیمار مستقیم توی دیتابیس می‌سازد
    return User.objects.create_user(
        username=username,
        password="StrongPass123x",
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role=User.Role.PATIENT,
    )


def test_search_by_name(receptionist_client, patient):
    make_patient("p1", "علی", "رضایی", "09121111111")

    response = receptionist_client.get(PATIENTS_URL, {"search": "رضایی"})

    assert response.status_code == 200
    assert [p["username"] for p in response.data] == ["p1"]


def test_search_by_phone(receptionist_client, patient):
    make_patient("p1", "علی", "رضایی", "09121111111")
    make_patient("p2", "رضا", "کریمی", "09352222222")

    # بخشی از شماره هم کافی است
    response = receptionist_client.get(PATIENTS_URL, {"search": "0935"})

    assert [p["username"] for p in response.data] == ["p2"]


def test_list_contains_only_patients(receptionist_client, patient, doctor):
    # سارا (بیمار)، دکتر و منشی داریم؛ فقط بیمارها باید توی لیست باشند
    make_patient("p1", "علی", "رضایی", "09121111111")

    response = receptionist_client.get(PATIENTS_URL)

    assert {p["username"] for p in response.data} == {"sara", "p1"}
