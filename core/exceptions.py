
from fastapi import status


class AppException(Exception):
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "APPLICATION_ERROR"
    default_message = "Application error"

    def __init__(self, msg: str | None = None, details: str | None = None):
        self.message = msg or self.default_message
        self.details = details

        super().__init__(self.message)

class NotFoundError(AppException):
    status_code=status.HTTP_404_NOT_FOUND
    error_code = "RESOURCE_NOT_FOUND"
    default_message = "Resource not found"

class ConflictError(AppException):
    status_code = status.HTTP_409_CONFLICT
    error_code = "RESOURCE_CONFLICT"
    default_message = "Resource conflict"

class ServerError(AppException):
    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code="INTERNAL_ERROR"
    default_message=""

class BadRequest(AppException):
    status_code=status.HTTP_400_BAD_REQUEST
    error_code="BAD_REQUEST"
    default_message=""

class DoctorNotFound(NotFoundError):
    error_code="DOCTOR_NOT_FOUND"
    default_message = "Doctor not found"

class PatientNotFound(NotFoundError):
    error_code="PATIENT_NOT_FOUND"
    default_message = "Patient not found"

class UserNotFound(NotFoundError):
    error_code="USER_NOT_FOUND"
    default_message = "User not found"

class RoleNotFound(NotFoundError):
    error_code="ROLE_NOT_FOUND"
    default_message="Role not found"

class AppointmentNotFound(NotFoundError):
    error_code="APPOINTMENT_NOT_FOUND"
    default_message="Appointment not found"

class PatientNotFound(NotFoundError):
    error_code="PATIENT_NOT_FOUND"
    default_message="Patient not found"

class AddressNotFound(NotFoundError):
    error_code="ADDRESS_NOT_FOUND"
    default_message="Address not found"

class WardNotFound(NotFoundError):
    error_code="WARD_NOT_FOUND"
    default_message="Ward not found"

class BillNotFound(NotFoundError):
    error_code="BILL_NOT_FOUND"
    default_message="Bill not found"

class AdmissionNotFound(NotFoundError):
    error_code="ADMISSION_NOT_FOUND"
    default_message="Admission not found"