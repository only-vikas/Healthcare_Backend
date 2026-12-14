"""Tests for Patient-Doctor mapping APIs."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from doctors.models import Doctor
from mappings.models import PatientDoctorMapping
from patients.models import Patient

User = get_user_model()


class MappingAPITests(APITestCase):
    """Integration tests for assigning, querying, and removing doctor-patient mappings."""

    def setUp(self):
        self.user_a = User.objects.create_user(
            email="owner@example.com",
            name="Owner User",
            password="StrongPassword!123",
        )
        self.user_b = User.objects.create_user(
            email="other@example.com",
            name="Other User",
            password="StrongPassword!123",
        )
        self.token_a = str(RefreshToken.for_user(self.user_a).access_token)
        self.token_b = str(RefreshToken.for_user(self.user_b).access_token)

        self.patient_a = Patient.objects.create(created_by=self.user_a, name="Alice Patient", age=30)
        self.patient_b = Patient.objects.create(created_by=self.user_b, name="Bob Patient", age=45)
        self.doctor_1 = Doctor.objects.create(name="Dr. Heart", specialization="Cardiology")
        self.doctor_2 = Doctor.objects.create(name="Dr. Brain", specialization="Neurology")

        self.list_url = reverse("mapping-list-create")

    def _auth_as(self, token: str):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_unauthenticated_mapping_access_rejected(self):
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.post(
                self.list_url,
                {"patient": self.patient_a.id, "doctor": self.doctor_1.id},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_assign_list_retrieve_by_patient_and_delete_mapping(self):
        self._auth_as(self.token_a)

        # Assign using patient/doctor keys
        res1 = self.client.post(
            self.list_url,
            {
                "patient": self.patient_a.id,
                "doctor": self.doctor_1.id,
                "notes": "Primary consultation",
            },
            format="json",
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        mapping_1_id = res1.data["id"]
        self.assertEqual(res1.data["doctor"]["id"], self.doctor_1.id)
        self.assertEqual(res1.data["patient"]["id"], self.patient_a.id)

        # Assign second doctor using patient_id/doctor_id keys
        res2 = self.client.post(
            self.list_url,
            {"patient_id": self.patient_a.id, "doctor_id": self.doctor_2.id},
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        mapping_2_id = res2.data["id"]

        # GET /api/mappings/ lists only mappings for user A's patients
        PatientDoctorMapping.objects.create(patient=self.patient_b, doctor=self.doctor_1)
        list_res = self.client.get(self.list_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 2)

        # GET /api/mappings/<patient_id>/ returns all doctors assigned to patient_a
        patient_mappings_url = reverse("mapping-detail", kwargs={"pk": self.patient_a.id})
        by_patient_res = self.client.get(patient_mappings_url)
        self.assertEqual(by_patient_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(by_patient_res.data), 2)
        doctor_ids = {item["doctor"]["id"] for item in by_patient_res.data}
        self.assertEqual(doctor_ids, {self.doctor_1.id, self.doctor_2.id})

        # DELETE /api/mappings/<id>/ removes mapping
        delete_url = reverse("mapping-detail", kwargs={"pk": mapping_1_id})
        del_res = self.client.delete(delete_url)
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PatientDoctorMapping.objects.filter(id=mapping_1_id).exists())

        # Remaining mapping for patient_a is still intact
        after_del_res = self.client.get(patient_mappings_url)
        self.assertEqual(len(after_del_res.data), 1)
        self.assertEqual(after_del_res.data[0]["id"], mapping_2_id)

    def test_duplicate_nonexistent_and_cross_user_mapping_guards(self):
        self._auth_as(self.token_a)

        # Create initial mapping
        first = self.client.post(
            self.list_url,
            {"patient": self.patient_a.id, "doctor": self.doctor_1.id},
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        mapping_id = first.data["id"]

        # Duplicate assignment rejected
        dup = self.client.post(
            self.list_url,
            {"patient": self.patient_a.id, "doctor": self.doctor_1.id},
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Non-existent patient or doctor IDs rejected
        bad_patient = self.client.post(
            self.list_url,
            {"patient": 99999, "doctor": self.doctor_1.id},
            format="json",
        )
        bad_doctor = self.client.post(
            self.list_url,
            {"patient": self.patient_a.id, "doctor": 99999},
            format="json",
        )
        self.assertEqual(bad_patient.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(bad_doctor.status_code, status.HTTP_400_BAD_REQUEST)

        # User A cannot assign doctor to User B's patient, view B's patient mappings, or delete B's mapping
        mapping_b = PatientDoctorMapping.objects.create(patient=self.patient_b, doctor=self.doctor_1)
        forbidden_create = self.client.post(
            self.list_url,
            {"patient": self.patient_b.id, "doctor": self.doctor_2.id},
            format="json",
        )
        forbidden_get = self.client.get(reverse("mapping-detail", kwargs={"pk": self.patient_b.id}))
        forbidden_del = self.client.delete(reverse("mapping-detail", kwargs={"pk": mapping_b.id}))
        self.assertEqual(forbidden_create.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(forbidden_get.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(forbidden_del.status_code, status.HTTP_403_FORBIDDEN)

        # Non-existent patient / mapping IDs on detail endpoint return 404
        self.assertEqual(
            self.client.get(reverse("mapping-detail", kwargs={"pk": 99999})).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(reverse("mapping-detail", kwargs={"pk": 99999})).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertTrue(PatientDoctorMapping.objects.filter(id=mapping_id).exists())
