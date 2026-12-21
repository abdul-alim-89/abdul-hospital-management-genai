import boto3

client = boto3.client("bedrock-runtime", region_name="us-east-1")

response = client.converse(
    modelId="amazon.nova-lite-v1:0",
    system=[{"text": "Be concise and accurate."}],
    messages=[
        {
            "role": "user",
            "content": [{"text": "What is python is simple words"}],
        }
    ],
    inferenceConfig={
        "maxTokens": 150,
        "temperature": 0.2,
    },
)

output_text = response["output"]["message"]["content"][0]["text"]
usage = response["usage"]
print("Reply:", output_text)
print("Tokens:", usage)