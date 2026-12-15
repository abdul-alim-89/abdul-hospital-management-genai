
# HMS AI Assistant – LLM Deployment Recommendation

## Project

AI-Powered Patient Enquiry and Appointment Assistant

## 1. Direct API – Groq

Advantages:
- Easy integration
- Quick development
- Low infrastructure maintenance

Limitations:
- External API dependency
- Must review provider data handling
- Less integration with existing AWS governance

Decision:
Use for development and synthetic test data,
subject to provider terms.

## 2. Managed Cloud – AWS Bedrock

Advantages:
- Managed foundation models
- IAM-based access control
- AWS monitoring integration
- AWS cost management
- Regional inference options

Limitations:
- Model-specific pricing
- Regional availability constraints
- Provider and model-specific data handling
  must be reviewed

Decision:
Preferred managed-cloud candidate for production.

## 3. Self-hosted LLM

Advantages:
- Greater infrastructure control
- Private deployment options
- Control over model hosting and data flow

Limitations:
- GPU infrastructure cost
- Maintenance responsibility
- Scaling complexity
- Model performance optimization

Decision:
Consider if the hospital requires
hospital-controlled inference infrastructure.

## 4. Final Recommendation

Recommend AWS Bedrock as the primary
managed-cloud candidate.

Keep Groq as a development and evaluation
provider.

Evaluate self-hosting if the hospital's
privacy requirements prohibit external
model processing.

## 5. Questions Before Production

1. Must all patient data remain in India?
2. Can patient data be sent to external LLMs?
3. What are the model's retention policies?
4. Is cross-region inference allowed?
5. Who can access patient interaction logs?
6. What encryption requirements apply?
7. What are the hospital's contractual
   and regulatory requirements?

## 6. Architecture

FastAPI
    |
    v
LLMClient
    |
    v
Provider Factory
    |
    +---- GroqProvider
    |
    +---- BedrockProvider
    |
    +---- Future Self-hosted Provider

All providers return the common LLMResponse.
