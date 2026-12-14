from fastapi import APIRouter
from api.v1 import (users, doctors, patients, 
                    auth, appointments, payments, bills, 
                    wards, admissions, wards,
                    services, departments)

v1_router = APIRouter(prefix="/api/v1")

# v1_router.include_router(health.router, prefix="/")
v1_router.include_router(users.router, prefix="/users")
v1_router.include_router(doctors.router, prefix="/doctors")
v1_router.include_router(patients.router, prefix="/patients")
v1_router.include_router(auth.router, prefix="/auth")

v1_router.include_router(appointments.router, prefix="/appointments")
v1_router.include_router(payments.router, prefix="/payments")
v1_router.include_router(bills.router, prefix="/bills")
# v1_router.include_router(wards.router)
v1_router.include_router(admissions.router, prefix="/admissions")
v1_router.include_router(wards.router, prefix='/wards')
v1_router.include_router(services.router, prefix="/services")
v1_router.include_router(departments.router, prefix="/departments")