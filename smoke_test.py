"""Send two fixed, non-client inputs to Amazon Bedrock."""

import json

import boto3
from botocore.exceptions import ClientError, ProfileNotFound

from config import AWS_PROFILE, AWS_REGION, CHAT_MODEL_ID, EMBEDDING_MODEL_ID


def main() -> int:
    step = "AWS setup"
    try:
        session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
        client = session.client("bedrock-runtime")

        step = "Nova 2 Lite"
        reply = client.converse(
            modelId=CHAT_MODEL_ID,
            messages=[{"role": "user", "content": [{"text": "Reply with OK."}]}],
            inferenceConfig={"maxTokens": 16, "temperature": 0},
        )
        blocks = reply["output"]["message"]["content"]
        if not any(block.get("text", "").strip() for block in blocks):
            print("Nova 2 Lite returned no text.")
            return 1
        print("Nova 2 Lite OK (text received)")

        step = "Titan Embeddings V2"
        response = client.invoke_model(
            modelId=EMBEDDING_MODEL_ID,
            contentType="application/json",
            body=json.dumps({"inputText": "Migration guidelines"}),
        )
        vector = json.loads(response["body"].read())["embedding"]
        if not isinstance(vector, list) or not vector:
            print("Titan returned no embedding.")
            return 1
        print(f"Titan Embeddings V2 OK ({len(vector)} dimensions)")
        return 0
    except ProfileNotFound:
        print(f"AWS profile '{AWS_PROFILE}' not found. Check aws configure list-profiles.")
    except ClientError as error:
        print(f"{step} failed ({error.response['Error']['Code']}). Check Bedrock access.")
    except Exception as error:
        print(f"{step} failed ({type(error).__name__}). Check AWS login and connectivity.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
