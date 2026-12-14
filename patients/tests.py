"""Tests for Patient management APIs and ownership isolation."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from patients.models import Patient

User = get_user_model()


class PatientAPITests(APITestCase):
    """Integration tests for Patient CRUD endpoints, ownership isolation, and validation."""

    def setUp(self):
        self.user_a = User.objects.create_user(
            email="usera@example.com",
            name="User A",
            password="StrongPassword!123",
        )
        self.user_b = User.objects.create_user(
            email="userb@example.com",
            name="User B",
            password="StrongPassword!123",
        )
        self.token_a = str(RefreshToken.for_user(self.user_a).access_token)
        self.token_b = str(RefreshToken.for_user(self.user_b).access_token)
        self.list_url = reverse("patient-list")

    def _auth_as(self, token: str):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unauthenticated_access_rejected(self):
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.post(self.list_url, {"name": "Jane Doe"}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_create_list_retrieve_update_delete_patient_lifecycle(self):
        self._auth_as(self.token_a)

        # Create
        create_res = self.client.post(
            self.list_url,
            {
                "name": "  John Doe  ",
                "age": 34,
                "gender": "male",
                "email": "John.Doe@Example.com",
                "phone": "+1-555-234-5678",
                "blood_group": "o+",
                "address": "42 Oak Street",
                "medical_history": "Mild asthma",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        patient_id = create_res.data["id"]
        self.assertEqual(create_res.data["name"], "John Doe")
        self.assertEqual(create_res.data["gender"], "Male")
        self.assertEqual(create_res.data["blood_group"], "O+")
        self.assertEqual(create_res.data["email"], "john.doe@example.com")
        self.assertEqual(create_res.data["created_by"], self.user_a.id)

        # List returns user A's patients only
        Patient.objects.create(created_by=self.user_b, name="User B Patient", age=50)
        list_res = self.client.get(self.list_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]["id"], patient_id)

        # Retrieve detail
        detail_url = reverse("patient-detail", kwargs={"pk": patient_id})
        get_res = self.client.get(detail_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data["name"], "John Doe")

        # Update via PUT
        put_res = self.client.put(
            detail_url,
            {
                "name": "Johnathan Doe",
                "age": 35,
                "gender": "Male",
                "phone": "+1-555-999-0000",
                "medical_history": "Resolved asthma",
            },
            format="json",
        )
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data["name"], "Johnathan Doe")
        self.assertEqual(put_res.data["age"], 35)

        # Delete
        del_res = self.client.delete(detail_url)
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Patient.objects.filter(id=patient_id).exists())

    def test_cross_user_patient_isolation(self):
        patient_a = Patient.objects.create(created_by=self.user_a, name="Private Patient")
        detail_url = reverse("patient-detail", kwargs={"pk": patient_a.id})

        self._auth_as(self.token_b)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.put(detail_url, {"name": "Tampered"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(self.client.delete(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Patient.objects.filter(id=patient_a.id).exists())

    def test_patient_validation_edge_cases(self):
        self._auth_as(self.token_a)
        future_date = (timezone.localdate() + timedelta(days=5)).isoformat()

        invalid_payloads = [
            {"name": " ", "age": 25},
            {"name": "Valid Name", "age": 200},
            {"name": "Valid Name", "age": -1},
            {"name": "Valid Name", "date_of_birth": future_date},
            {"name": "Valid Name", "phone": "123"},
            {"name": "Valid Name", "blood_group": "Z+"},
            {"name": "Valid Name", "gender": "Unknown"},
        ]
        for payload in invalid_payloads:
            res = self.client.post(self.list_url, payload, format="json")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, msg=f"Failed on {payload}")
            self.assertIn("error", res.data)
