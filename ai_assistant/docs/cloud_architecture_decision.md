
# HMS AI Assistant – Cloud Architecture Decision

## 1. Project Overview

Project: AI-Powered Patient Enquiry and Appointment Assistant

Domain: Healthcare / Hospital Management System

Primary functionality:
- Patient enquiry understanding
- Department identification
- Doctor recommendations
- Appointment availability checking
- Natural language responses

## 2. Selected Cloud

Selected Cloud: AWS

Managed LLM Service: Amazon Bedrock

Primary Region: ap-south-1 (Mumbai)

Existing Direct API: Groq

Architecture:
- Groq for development and controlled testing
- AWS Bedrock as the proposed managed-cloud provider
- Common LLMClient interface
- Common LLMResponse structure

## 3. Why AWS?

- Managed foundation model infrastructure
- IAM-based access control
- CloudWatch monitoring
- AWS Budgets for spending alerts
- Regional infrastructure options
- Integration with existing Python application

## 4. Healthcare Constraints

- Indian DPDP Act and applicable DPDP Rules
- ABDM requirements, if applicable
- Patient data privacy
- Data residency requirements
- Encryption in transit and at rest
- Least-privilege IAM permissions
- Hospital approval and contractual requirements
- Data retention and deletion policies

## 5. Data Privacy Decision

Before production deployment:

- Verify model-specific regional inference.
- Verify prompt retention and abuse-monitoring policies.
- Obtain hospital approval for external processing.
- Avoid sending unnecessary patient identifiers.
- Never put patient-identifiable information in application logs.
- Verify applicable legal and contractual requirements.

## 6. Final Decision

AWS Bedrock is the preferred managed-cloud
candidate for the HMS AI Assistant.

Production approval is conditional on:
- Hospital security approval
- Data residency verification
- Privacy and compliance review
- Model availability and cost evaluation
