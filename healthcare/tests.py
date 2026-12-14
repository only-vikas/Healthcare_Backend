"""End-to-end integration tests and global error-handling verification."""

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class EndToEndHealthcareIntegrationTests(APITestCase):
    """Simulates a complete API client flow across auth, patients, doctors, and mappings."""

    def test_api_root_returns_endpoint_directory(self):
        self.assertEqual(reverse("api-root"), "/")
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["service"], "Healthcare Backend API")
        self.assertIn("endpoints", response.data)
        self.assertIn("patients", response.data["endpoints"])
        self.assertIn("doctors", response.data["endpoints"])
        self.assertIn("mappings", response.data["endpoints"])

    def test_full_healthcare_api_journey_and_cascade(self):
        # 1. Register a new user
        reg_res = self.client.post(
            reverse("auth-register"),
            {
                "name": "Dr. Admin Coordinator",
                "email": "coordinator@clinic.org",
                "password": "ClinicPassword!2026",
            },
            format="json",
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)

        # 2. Log in to acquire JWT access token
        login_res = self.client.post(
            reverse("auth-login"),
            {"email": "coordinator@clinic.org", "password": "ClinicPassword!2026"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        access_token = login_res.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")

        # 3. Create patients (POST) and list (GET)
        p1 = self.client.post(
            reverse("patient-list"),
            {
                "name": "Liam Carter",
                "age": 42,
                "gender": "Male",
                "phone": "+1-555-310-1000",
                "blood_group": "A+",
            },
            format="json",
        )
        p2 = self.client.post(
            reverse("patient-list"),
            {"name": "Maya Lin", "age": 28, "gender": "Female"},
            format="json",
        )
        self.assertEqual(p1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(p2.status_code, status.HTTP_201_CREATED)
        p1_id = p1.data["id"]

        patients_list = self.client.get(reverse("patient-list"))
        self.assertEqual(patients_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(patients_list.data), 2)

        # 4. Update patient via PUT and PATCH
        p1_detail_url = reverse("patient-detail", kwargs={"pk": p1_id})
        put_patient = self.client.put(
            p1_detail_url,
            {
                "name": "Liam R. Carter",
                "age": 43,
                "gender": "Male",
                "phone": "+1-555-310-9999",
                "address": "101 Wellness Blvd",
            },
            format="json",
        )
        self.assertEqual(put_patient.status_code, status.HTTP_200_OK)
        self.assertEqual(put_patient.data["name"], "Liam R. Carter")
        self.assertEqual(put_patient.data["age"], 43)

        patch_patient = self.client.patch(
            p1_detail_url, {"medical_history": "Hypertension"}, format="json"
        )
        self.assertEqual(patch_patient.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_patient.data["medical_history"], "Hypertension")

        # 5. Create doctors (POST), list (GET), and update (PUT / PATCH)
        d1 = self.client.post(
            reverse("doctor-list"),
            {
                "name": "Dr. Priya Nair",
                "specialization": "Cardiology",
                "email": "priya@metrohealth.org",
                "license_number": "LIC-CARD-88",
                "experience_years": 15,
            },
            format="json",
        )
        d2 = self.client.post(
            reverse("doctor-list"),
            {
                "name": "Dr. Marcus Bell",
                "specialization": "Endocrinology",
                "email": "marcus@metrohealth.org",
            },
            format="json",
        )
        self.assertEqual(d1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(d2.status_code, status.HTTP_201_CREATED)
        d1_id, d2_id = d1.data["id"], d2.data["id"]

        doctors_list = self.client.get(reverse("doctor-list"))
        self.assertEqual(doctors_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(doctors_list.data), 2)

        d1_detail_url = reverse("doctor-detail", kwargs={"pk": d1_id})
        put_doctor = self.client.put(
            d1_detail_url,
            {
                "name": "Dr. Priya Nair MD",
                "specialization": "Preventive Cardiology",
                "email": "priya@metrohealth.org",
                "license_number": "LIC-CARD-88",
                "experience_years": 16,
                "hospital_name": "Metro Heart Hospital",
            },
            format="json",
        )
        self.assertEqual(put_doctor.status_code, status.HTTP_200_OK)
        self.assertEqual(put_doctor.data["hospital_name"], "Metro Heart Hospital")

        # 6. Assign doctors to patient via POST /api/mappings/
        m1 = self.client.post(
            reverse("mapping-list-create"),
            {"patient": p1_id, "doctor": d1_id, "notes": "Cardiology checkup"},
            format="json",
        )
        m2 = self.client.post(
            reverse("mapping-list-create"),
            {"patient": p1_id, "doctor": d2_id, "notes": "Metabolic consult"},
            format="json",
        )
        self.assertEqual(m1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(m2.status_code, status.HTTP_201_CREATED)

        # 7. Retrieve all mappings & patient-specific assigned doctors
        all_mappings = self.client.get(reverse("mapping-list-create"))
        self.assertEqual(all_mappings.status_code, status.HTTP_200_OK)
        self.assertEqual(len(all_mappings.data), 2)

        patient_doctors = self.client.get(reverse("mapping-detail", kwargs={"pk": p1_id}))
        self.assertEqual(patient_doctors.status_code, status.HTTP_200_OK)
        self.assertEqual(len(patient_doctors.data), 2)

        # 8. Remove one mapping and verify
        del_mapping = self.client.delete(
            reverse("mapping-detail", kwargs={"pk": m1.data["id"]})
        )
        self.assertEqual(del_mapping.status_code, status.HTTP_204_NO_CONTENT)
        remaining = self.client.get(reverse("mapping-detail", kwargs={"pk": p1_id}))
        self.assertEqual(len(remaining.data), 1)
        self.assertEqual(remaining.data[0]["doctor"]["id"], d2_id)

        # 9. Deleting patient cascades remaining mappings cleanly
        del_patient = self.client.delete(p1_detail_url)
        self.assertEqual(del_patient.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(len(self.client.get(reverse("mapping-list-create")).data), 0)

        # 10. Deleting doctor succeeds cleanly
        del_doctor = self.client.delete(d1_detail_url)
        self.assertEqual(del_doctor.status_code, status.HTTP_204_NO_CONTENT)

    def test_global_error_handling_pagination_and_edge_cases(self):
        # Register & authenticate
        reg = self.client.post(
            reverse("auth-register"),
            {
                "name": "Edge Tester",
                "email": "edge@clinic.org",
                "password": "EdgePassword!2026",
            },
            format="json",
        )
        token = reg.data["tokens"]["access"]

        # Corrupt JWT token -> 401 JSON
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid.jwt.token")
        bad_jwt = self.client.get(reverse("patient-list"))
        self.assertEqual(bad_jwt.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("error", bad_jwt.data)

        # Valid auth
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        # Malformed JSON body -> 400 JSON
        bad_json = self.client.post(
            reverse("patient-list"),
            data="{not-valid-json",
            content_type="application/json",
        )
        self.assertEqual(bad_json.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(bad_json.data["error"]["code"], "parse_error")

        # Non-object JSON array payload -> 400 JSON
        list_payload = self.client.post(
            reverse("doctor-list"),
            data="[]",
            content_type="application/json",
        )
        self.assertEqual(list_payload.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", list_payload.data)

        # Missing required fields on PUT -> 400 JSON
        patient = self.client.post(
            reverse("patient-list"), {"name": "Put Target"}, format="json"
        ).data
        bad_put = self.client.put(
            reverse("patient-detail", kwargs={"pk": patient["id"]}),
            {"age": 33},
            format="json",
        )
        self.assertEqual(bad_put.status_code, status.HTTP_400_BAD_REQUEST)

        # Method not allowed -> 405 JSON
        bad_method = self.client.put(reverse("mapping-list-create"), {}, format="json")
        self.assertEqual(bad_method.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(bad_method.data["error"]["code"], "method_not_allowed")

        # Unknown URL & non-integer ID -> 404 JSON
        unknown_url = self.client.get("/api/does-not-exist/")
        self.assertEqual(unknown_url.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(unknown_url.json()["error"]["code"], "not_found")

        bad_id_url = self.client.get("/api/patients/not-a-number/")
        self.assertEqual(bad_id_url.status_code, status.HTTP_404_NOT_FOUND)

        # Optional pagination works when query params are passed
        for idx in range(3):
            self.client.post(
                reverse("patient-list"), {"name": f"Paginated Patient {idx}"}, format="json"
            )
        paged = self.client.get(f"{reverse('patient-list')}?page=1&page_size=2")
        self.assertEqual(paged.status_code, status.HTTP_200_OK)
        self.assertEqual(paged.data["count"], 4)
        self.assertEqual(len(paged.data["results"]), 2)

        out_of_range = self.client.get(f"{reverse('patient-list')}?page=99")
        self.assertEqual(out_of_range.status_code, status.HTTP_404_NOT_FOUND)
