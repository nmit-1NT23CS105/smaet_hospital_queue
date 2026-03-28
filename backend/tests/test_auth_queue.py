def auth_headers(token: str) -> dict[str, str]:
    return {'Authorization': f'Bearer {token}'}


def register_patient(client, *, full_name: str, email: str, password: str = 'Patient@123') -> dict:
    response = client.post(
        '/api/auth/register',
        json={
            'full_name': full_name,
            'email': email,
            'password': password,
            'phone': '+91 99999 99999',
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(client, *, email: str, password: str) -> dict:
    response = client.post('/api/auth/login', json={'email': email, 'password': password})
    assert response.status_code == 200, response.text
    return response.json()


def test_demo_hospital_is_seeded(client):
    response = client.get('/api/patients/hospitals')
    assert response.status_code == 200
    assert 'CityCare Demo Hospital' in [hospital['name'] for hospital in response.json()]


def test_demo_admin_login_works(client):
    login_payload = login(client, email='admin@citycare.health', password='Admin@12345')
    assert login_payload['user']['role'] == 'admin'
    assert login_payload['user']['email'] == 'admin@citycare.health'


def test_admin_is_scoped_to_assigned_hospital(client):
    admin_login = login(client, email='admin@citycare.health', password='Admin@12345')
    headers = auth_headers(admin_login['access_token'])

    hospitals_response = client.get('/api/admin/hospitals', headers=headers)
    assert hospitals_response.status_code == 200
    hospitals = hospitals_response.json()
    assert len(hospitals) == 1
    assert hospitals[0]['name'] == 'CityCare Demo Hospital'

    create_response = client.post(
        '/api/admin/hospitals',
        headers=headers,
        json={
            'name': 'Another Hospital',
            'slug': 'another-hospital',
            'address': 'Other street',
            'timezone': 'Asia/Kolkata',
            'contact_phone': '+91 90000 11111',
        },
    )
    assert create_response.status_code == 403


def test_patient_registration_and_login_flow(client):
    registration = register_patient(client, full_name='Asha Menon', email='asha@example.com')
    assert registration['user']['role'] == 'patient'
    assert registration['access_token']

    login_payload = login(client, email='asha@example.com', password='Patient@123')
    assert login_payload['user']['email'] == 'asha@example.com'
    me_response = client.get('/api/auth/me', headers=auth_headers(login_payload['access_token']))
    assert me_response.status_code == 200
    assert me_response.json()['full_name'] == 'Asha Menon'


def test_emergency_patient_is_prioritized_in_queue(client):
    first_patient = register_patient(client, full_name='Riya Patel', email='riya@example.com')
    second_patient = register_patient(client, full_name='Kabir Shah', email='kabir@example.com')

    hospitals = client.get('/api/patients/hospitals')
    assert hospitals.status_code == 200
    hospital_id = hospitals.json()[0]['id']

    doctors = client.get(f'/api/patients/doctors?hospital_id={hospital_id}')
    assert doctors.status_code == 200
    doctor = next(item for item in doctors.json() if item['email'] == 'dr.arya@citycare.health')

    book_payload = {
        'hospital_id': hospital_id,
        'department_id': doctor['department_id'],
        'doctor_id': doctor['user_id'],
        'scheduled_start': '2030-01-01T10:00:00Z',
        'reason': 'Routine consultation',
    }

    first_response = client.post(
        '/api/patients/appointments',
        json={**book_payload, 'is_emergency': False},
        headers=auth_headers(first_patient['access_token']),
    )
    assert first_response.status_code == 201, first_response.text

    emergency_response = client.post(
        '/api/patients/appointments',
        json={**book_payload, 'is_emergency': True, 'reason': 'Chest discomfort'},
        headers=auth_headers(second_patient['access_token']),
    )
    assert emergency_response.status_code == 201, emergency_response.text

    doctor_login = login(client, email='dr.arya@citycare.health', password='Doctor@123')
    queue_response = client.get('/api/doctors/me/queue?queue_date=2030-01-01', headers=auth_headers(doctor_login['access_token']))
    assert queue_response.status_code == 200, queue_response.text

    queue = queue_response.json()
    assert queue['total_active'] == 2
    assert queue['items'][0]['patient_name'] == 'Kabir Shah'
    assert queue['items'][0]['is_emergency'] is True
    assert queue['items'][0]['reason'] == 'Chest discomfort'
    assert queue['items'][0]['patient_phone'] == '+91 99999 99999'
    assert queue['items'][1]['patient_name'] == 'Riya Patel'