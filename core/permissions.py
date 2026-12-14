# from enum import Enum


# class Permission(str, Enum):
#     APPOINTMENT_CREATE = "appointment:create"
#     APPOINTMENT_READ = "appointment:read"
#     APPOINTMENT_UPDATE = "appointment:update"
#     APPOINTMENT_CANCEL = "appointment:cancel"
#     APPOINTMENT_DELETE = "appointment:delete"
#     APPOINTMENT_RECEIPT = "appointment:receipt"
#     DOCTOR_CREATE = ""
#     DOCTOR_READ = ""
#     DOCTOR_DELETE = ""
#     DOCTOR_UPDATE = ""
#     PATIENT_CREATE = ""
#     PATIENT_DELETE = ""
#     PATIENT_UPDATE = ""
#     PATIENT_READ = ""

# ROLE_PERMISSION = {
#     "patient" : {
#         Permission.APPOINTMENT_CREATE,
#         Permission.APPOINTMENT_CANCEL,
#         Permission.APPOINTMENT_READ,
#         Permission.APPOINTMENT_RECEIPT,
#         Permission.APPOINTMENT_UPDATE,
#         Permission.PATIENT_CREATE,
#         Permission.PATIENT_READ,
#         Permission.PATIENT_UPDATE 
#         },

#     "admin":{
#         Permission.APPOINTMENT_CREATE,
#         Permission.APPOINTMENT_CANCEL,
#         Permission.APPOINTMENT_READ,
#         Permission.APPOINTMENT_DELETE,
#         Permission.APPOINTMENT_RECEIPT,
#         Permission.APPOINTMENT_UPDATE,
#         Permission.PATIENT_CREATE,
#         Permission.PATIENT_READ,
#         Permission.PATIENT_UPDATE,
#         Permission.PATIENT_DELETE,
#         Permission.DOCTOR_CREATE,
#         Permission.DOCTOR_DELETE,
#         Permission.DOCTOR_READ,
#         Permission.DOCTOR_UPDATE
#     }


# }