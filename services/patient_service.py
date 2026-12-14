import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload, selectinload

from core.logging_config import get_logger
from core.exceptions import PatientNotFound
from models.address import Address, Country, State
from models.patients import Patient
from utils.generate import generate_patient_code

logger = get_logger(__name__)

def country_exits(db: Session, country_id: int):
    country = db.get(Country, country_id)
    return country

def state_exits(db: Session, state_id:int, country_id: int):
    state = db.scalars(select(State).where(
        State.country_id == country_id,
        State.id == state_id
    )).first()
    return state

def check_unique_patient(db: Session, first_name: str, last_name: str, phone: str, age: int):

     clean_f_name = first_name.lower()
     clen_l_name = last_name.lower()

     patient = db.scalars(select(Patient).where(
          func.lower(Patient.first_name) == clean_f_name,
          func.lower(Patient.last_name) == clen_l_name,
          Patient.phone == phone,
          Patient.age == age
          )).first()
     return patient

def patient_exits(db: Session, patient_id: int):

     patient = db.get(Patient, patient_id)

     return patient

def patient_aadhar_exits(db: Session, aadhaar_number: str):

     patient = db.scalars(select(Patient).where(Patient.aadhaar_number == aadhaar_number)).first()

     return patient
     

def create_patient_in_db(db: Session, patient_data):

    first_name = patient_data.first_name.strip()
    last_name = patient_data.last_name.strip()
    phone = patient_data.phone.strip()
    age = patient_data.age

    if patient_data.aadhaar_number is not None:
         aadhar_exit = patient_aadhar_exits(db, aadhaar_number=patient_data.aadhaar_number)
         if aadhar_exit is not None:
              raise HTTPException(
              status_code=status.HTTP_409_CONFLICT,
              detail="Aadhar number already exit"
         )

    patient = check_unique_patient(db, first_name, last_name, phone, age)

    #print(patient)

    if patient is not None:
         logger.warning("patient_already_exit", patient_id=patient.id)
         raise HTTPException(
              status_code=status.HTTP_409_CONFLICT,
              detail="patient already exit"

         )

    if patient_data.address is not None:
        
        country_id, state_id = patient_data.address.country_id, patient_data.address.state_id

        if country_id is not None:
            country = country_exits(db, country_id)

            if country is None:
                logger.warning("country_not_found", country_id=country_id)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Country not found"
                )
        if state_id is not None and country_id is not None:

            state = state_exits(db, state_id, country_id)
            if state is None:
                        logger.warning("state_not_found", state_id_id=state_id)
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                            detail="State not found"
                        )
    temp_code = f"TEMP-{uuid.uuid4()}"
    patient = Patient(
         first_name=first_name,
         last_name=last_name,
         email=patient_data.email,
         phone=phone,
         gender=patient_data.gender,
         dob=patient_data.dob,
         age=age,
         blood_group=patient_data.blood_group,
         patient_code=temp_code,
         aadhaar_number=patient_data.aadhaar_number
         )
    try:
        db.add(patient)
        db.flush()
        patient.patient_code = generate_patient_code(patient.id)

        #print(patient_data)

        if patient_data.address is not None:
            db.add(
            Address(
                patient_id=patient.id,
                address_line_1=patient_data.address.address_line_1,
                address_line_2=patient_data.address.address_line_2,
                city=patient_data.address.city,
                state_id=patient_data.address.state_id,
                pincode=patient_data.address.pincode,
                country_id=patient_data.address.country_id,
            )
            )
        db.commit()
        db.refresh(patient)
        return patient
    
    except IntegrityError:
         db.rollback()
         logger.warning("patient_already_exit", patient_id=patient.id)
         raise HTTPException(
              status_code=status.HTTP_409_CONFLICT,
              detail="Patient already exists with this unique detail (phone number, email, or patient code)."
         )
    except SQLAlchemyError:
        db.rollback()
        logger.exception("patient_creation_failed", patient_id=patient.id)
        raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="An error occurred while creating the patient"
                            )
    

def get_single_patient_from_db(db: Session, patient_id: int):
     try:
          patient = patient_exits(db, patient_id)

          if patient is None:
               logger.warning("patient_not_found", patient_id=patient_id)
               raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="patient not found"
               )

          stmt = select(Patient).options(
               joinedload(Patient.addresses)
               .joinedload(Address.country),
               joinedload(Patient.addresses)
               .joinedload(Address.state)).where(
                    Patient.id == patient_id
               )
          result = db.scalars(stmt).unique().first()

          return result
     except SQLAlchemyError:
        logger.exception(
            "patient_fetch_failed",
            patient_id=patient_id,
            operation="get_single_patient",
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching the patient",
        )

def get_all_patients_from_db(db: Session, filter):

     

    try:
     page = filter.page
     limit = filter.limit
     skip = (page - 1) * limit

     stmt = select(Patient).options(selectinload(Patient.addresses))

     if filter.phone is not None:
          stmt = stmt.where(Patient.phone == filter.phone.strip())

     if filter.name is not None:
          name = filter.name.strip()

          if name:
               stmt = stmt.where(or_(
                    Patient.first_name.ilike(f"%{name}%"),
                    Patient.last_name.ilike(f"%{name}%")
               ))

     if filter.aadhaar_number and filter.aadhaar_number.strip():
          aadhaar = filter.aadhaar_number.strip()
          stmt = stmt.where(Patient.aadhaar_number == aadhaar)

     count_stmt = select(func.count()).select_from(
            stmt.order_by(None).subquery()
        )
     total_count = db.scalar(count_stmt) or 0

     stmt = stmt.order_by(Patient.created_at.desc()).limit(limit).offset(skip)
     result = db.scalars(stmt).unique().all()
     return result, total_count
    
    except SQLAlchemyError:
            logger.exception(
                "patient_fetch_failed",
                operation="get_all_patient",
            )
    
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while fetching patients",
            )
    

def delete_patient_in_db(db: Session, patient_id: int):
     try:
          patient = patient_exits(db, patient_id)

          if patient is None:
               logger.warning("patient_not_found", patient_id=patient_id, opration="delete_patient")
               raise PatientNotFound()
          
          db.delete(patient)
          db.commit()
     except IntegrityError:
          db.rollback()
          logger.warning("patient_conflict", patient_id=patient.id, operation="delete_patient")
          raise HTTPException(
               status_code=status.HTTP_400_BAD_REQUEST,
               detail="Cannot delete this patient because associated records still exits"
               
          )
     except SQLAlchemyError:
          logger.exception(
                          "patient_fetch_failed",
                          operation="delete_patient",
                      )
          raise HTTPException(
               status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
               detail="An error occurred while deleting the patient")
     return {"success": True, "message": "Patient deleted successfully"}

def update_patient_in_db(db: Session, patient_data, patient_id):
     try:
        patient = patient_exits(db, patient_id)
        if patient is None:
            raise PatientNotFound()
        
        if patient_data.email is not None:
             email_exit = db.scalar(
                  select(Patient).where(
                       Patient.email == patient_data.email,
                       Patient.id != patient_id,
                       )
                       )
             if email_exit is not None:
                  raise HTTPException(
                       status_code=status.HTTP_409_CONFLICT,
                       detail="Email already exists",
                       )
             
        if patient_data.aadhaar_number is not None:
             exit_aadhaar = patient_aadhar_exits(db, patient_data.aadhaar_number)

             if exit_aadhaar is not None:
                  raise HTTPException(
                       status_code=status.HTTP_409_CONFLICT,
                       detail="Aadhaar already exit"
                  )

             
        updated_data = patient_data.model_dump(exclude_unset=True, exclude_none=True, exclude={"address"})

        for key, data in updated_data.items():
            if hasattr(patient, key):
                setattr(patient, key, data)

        if patient_data.address is not None:
            get_address = db.scalars(select(Address).where(
                 Address.patient_id == patient_id
                 
            )).first()
            #print("address", get_address)
            address_data = patient_data.address.model_dump(exclude_unset=True, exclude_none=True)
            for key, data in address_data.items():
                if hasattr(get_address, key):
                        setattr(get_address, key, data)
        db.commit()
        db.refresh(patient)
     except IntegrityError:
          db.rollback()
          raise HTTPException(
               status_code=status.HTTP_400_BAD_REQUEST,
               detail="Cannot update this patient record. This is conflict"
               )
     except SQLAlchemyError:
          db.rollback()
          raise HTTPException(
                         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                         detail="An error occurred while updating the patient")
     return patient

    
          

     



     





