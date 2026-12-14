"""Tests for Doctor management APIs."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from doctors.models import Doctor

User = get_user_model()


class DoctorAPITests(APITestCase):
    """Integration tests for Doctor CRUD endpoints, uniqueness checks, and validation."""

    def setUp(self):
        self.user_a = User.objects.create_user(
            email="docadmin@example.com",
            name="Doc Admin",
            password="StrongPassword!123",
        )
        self.user_b = User.objects.create_user(
            email="staff@example.com",
            name="Clinic Staff",
            password="StrongPassword!123",
        )
        self.token_a = str(RefreshToken.for_user(self.user_a).access_token)
        self.token_b = str(RefreshToken.for_user(self.user_b).access_token)
        self.list_url = reverse("doctor-list")

    def _auth_as(self, token: str):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unauthenticated_doctor_access_rejected(self):
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.post(
                self.list_url,
                {"name": "Dr. Strange", "specialization": "Neurosurgery"},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_doctor_crud_lifecycle_and_shared_listing(self):
        self._auth_as(self.token_a)
        create_res = self.client.post(
            self.list_url,
            {
                "name": "  Elena Vance  ",
                "specialization": "Cardiology",
                "email": "Elena.Vance@Hospital.ORG",
                "phone": "+1-555-818-1234",
                "license_number": "MD-CARD-101",
                "experience_years": 12,
                "hospital_name": "Metro Heart Center",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        doctor_id = create_res.data["id"]
        self.assertEqual(create_res.data["name"], "Elena Vance")
        self.assertEqual(create_res.data["email"], "elena.vance@hospital.org")

        # Another authenticated user can list and retrieve all doctors
        self._auth_as(self.token_b)
        list_res = self.client.get(self.list_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

        detail_url = reverse("doctor-detail", kwargs={"pk": doctor_id})
        get_res = self.client.get(detail_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data["specialization"], "Cardiology")

        # PUT keeping same email/license_number must succeed without self-conflict
        put_res = self.client.put(
            detail_url,
            {
                "name": "Elena Vance MD",
                "specialization": "Interventional Cardiology",
                "email": "elena.vance@hospital.org",
                "license_number": "MD-CARD-101",
                "experience_years": 13,
            },
            format="json",
        )
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data["experience_years"], 13)
        self.assertEqual(put_res.data["specialization"], "Interventional Cardiology")

        # DELETE removes doctor
        del_res = self.client.delete(detail_url)
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Doctor.objects.filter(id=doctor_id).exists())

    def test_multiple_doctors_without_optional_unique_fields_and_duplicate_checks(self):
        self._auth_as(self.token_a)

        # Two doctors with empty/omitted email and license_number should not collide
        r1 = self.client.post(
            self.list_url,
            {"name": "Dr. One", "specialization": "Pediatrics", "email": "", "license_number": ""},
            format="json",
        )
        r2 = self.client.post(
            self.list_url,
            {"name": "Dr. Two", "specialization": "Dermatology"},
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

        # Duplicate email and license rejected case-insensitively
        self.client.post(
            self.list_url,
            {
                "name": "Dr. Unique",
                "specialization": "Oncology",
                "email": "unique@clinic.com",
                "license_number": "LIC-999",
            },
            format="json",
        )
        dup_email = self.client.post(
            self.list_url,
            {
                "name": "Dr. Copy",
                "specialization": "Oncology",
                "email": "UNIQUE@CLINIC.COM",
            },
            format="json",
        )
        dup_lic = self.client.post(
            self.list_url,
            {
                "name": "Dr. Copy 2",
                "specialization": "Oncology",
                "license_number": "lic-999",
            },
            format="json",
        )
        self.assertEqual(dup_email.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(dup_lic.status_code, status.HTTP_400_BAD_REQUEST)

    def test_doctor_validation_edge_cases_and_filter(self):
        self._auth_as(self.token_a)
        Doctor.objects.create(name="Dr. Cardio", specialization="Cardiology", hospital_name="CityCare")
        Doctor.objects.create(name="Dr. Neuro", specialization="Neurology", hospital_name="BrainInst")

        filter_res = self.client.get(f"{self.list_url}?specialization=cardio")
        self.assertEqual(filter_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filter_res.data), 1)
        self.assertEqual(filter_res.data[0]["name"], "Dr. Cardio")

        for bad_payload in [
            {"name": " ", "specialization": "General"},
            {"name": "Dr. Bad", "specialization": ""},
            {"name": "Dr. Bad", "specialization": "General", "experience_years": 95},
            {"name": "Dr. Bad", "specialization": "General", "phone": "abc"},
        ]:
            res = self.client.post(self.list_url, bad_payload, format="json")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, msg=f"Failed on {bad_payload}")

        not_found = self.client.get(reverse("doctor-detail", kwargs={"pk": 99999}))
        self.assertEqual(not_found.status_code, status.HTTP_404_NOT_FOUND)
