from fastapi import FastAPI, Header, HTTPException, Request
from ai_assistant.reliability.user_limiter import check_user_rate_limit


MAX_REQUESTS_PER_MINUTE = 5
MAX_REQUESTS_PER_DAY = 30

MAX_REQUEST_SIZE = 5000
MAX_MESSAGE_LENGTH = 1000

MAX_INPUT_TOKENS = 500
MAX_OUTPUT_TOKENS = 300

PROVIDER_TIMEOUT = 15


# ============================================================
# 11. COMMON VALIDATION
# ============================================================
def estimate_tokens(text):

    # Approximation for demonstration.
    # Production: use the actual model tokenizer.

    return max(1, len(text) // 4)

def validate_request(payload, user_id):

    if not user_id or len(user_id) > 100:

        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )

    input_tokens = estimate_tokens(payload.message)

    if input_tokens > MAX_INPUT_TOKENS:

        raise HTTPException(
            status_code=413,
            detail="Input token limit exceeded"
        )

    check_user_rate_limit(user_id)

    return input_tokens




# ============================================================
# 12. VALIDATED CHAT ENDPOINT
# ============================================================


# ============================================================
# 15. TESTS: MOCKED PROVIDER
# ============================================================

# Run tests using:
# pytest customer_support.py -v

# def test_successful_chat():

#     from fastapi.testclient import TestClient

#     class MockProvider:

#         def chat(self, message):

#             return {
#                 "reply": "Please share your order ID.",
#                 "input_tokens": 10,
#                 "output_tokens": 8
#             }

#     app.state.provider = MockProvider()

#     with TestClient(app) as client:

#         response = client.post(
#             "/chat",
#             headers={"X-User-ID": "test-user-1"},
#             json={"message": "Where is my order?"}
#         )

#         assert response.status_code == 200

#         data = response.json()

#         assert data["fallback"] is False
#         assert data["reply"] == "Please share your order ID."


# def test_provider_timeout_fallback():

#     from fastapi.testclient import TestClient

#     class TimeoutProvider:

#         def chat(self, message):
#             raise TimeoutError("Provider timeout")

#     app.state.provider = TimeoutProvider()

#     with TestClient(app) as client:

#         response = client.post(
#             "/chat",
#             headers={"X-User-ID": "test-user-2"},
#             json={"message": "I need a refund"}
#         )

#         assert response.status_code == 200

#         data = response.json()

#         assert data["fallback"] is True
#         assert data["provider"] == "fallback"


# def test_malformed_response_fallback():

#     from fastapi.testclient import TestClient

#     class MalformedProvider:

#         def chat(self, message):

#             return {
#                 "reply": None
#             }

#     app.state.provider = MalformedProvider()

#     with TestClient(app) as client:

#         response = client.post(
#             "/chat",
#             headers={"X-User-ID": "test-user-3"},
#             json={"message": "Track my order"}
#         )

#         assert response.status_code == 200

#         assert response.json()["fallback"] is True


# def test_message_size_limit():

#     from fastapi.testclient import TestClient

#     with TestClient(app) as client:

#         response = client.post(
#             "/chat",
#             headers={"X-User-ID": "test-user-4"},
#             json={"message": "A" * 1001}
#         )

#         assert response.status_code == 422


# def test_rate_limit():

#     from fastapi.testclient import TestClient

#     class MockProvider:

#         def chat(self, message):

#             return {
#                 "reply": "How can I help?",
#                 "input_tokens": 5,
#                 "output_tokens": 5
#             }

#     app.state.provider = MockProvider()

#     with TestClient(app) as client:

#         user_id = "rate-limit-user"

#         for i in range(5):

#             response = client.post(
#                 "/chat",
#                 headers={"X-User-ID": user_id},
#                 json={"message": "Hello"}
#             )

#             assert response.status_code == 200

#         response = client.post(
#             "/chat",
#             headers={"X-User-ID": user_id},
#             json={"message": "Hello"}
        # )

        # assert response.status_code == 429