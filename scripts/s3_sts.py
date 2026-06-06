#!/usr/bin/python3
import boto3
from botocore.exceptions import BotoCoreError, ClientError
import sys
import requests
from os.path import exists

def validate_args(operation, oidc_token_endpoint, oidc_client_id, s3_compatible_endpoint, sts_client_id, role_arn, region, bucket_name, local_file, remote_file):
    print("\nArguments Provided:")
    print(f"operation: {operation}")
    print(f"oidc_token_endpoint: {oidc_token_endpoint}")
    print(f"oidc_client_id: {oidc_client_id}")
    print(f"s3_compatible_endpoint: {s3_compatible_endpoint}")
    print(f"sts_client_id: {sts_client_id}")
    print(f"role_arn: {role_arn}")
    print(f"region: {region}")
    print(f"bucket_name: {bucket_name}")
    print(f"local_file: {local_file}")
    print(f"remote_file: {remote_file}")

def upload_file_to_bucket(s3_client, bucket, file_path, object_name):
    print(f"Uploading {file_path} to {bucket}/{object_name}...")
    if not exists(file_path):
        print(f"Error: The local file '{file_path}' does not exist.")
        return False
    try:
        s3_client.upload_file(file_path, bucket, object_name)
        print("Upload successful.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while attempting to upload the file: {e}")
        return False
    return True

def download_file_from_bucket(s3_client, bucket, object_name, destination_path):
    print(f"Downloading {bucket}/{object_name} to {destination_path}...")
    try:
        s3_client.download_file(bucket, object_name, destination_path)
        print("Download successful.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while attempting to download the file: {e}")
        return False
    return True

def remove_remote_file_from_bucket(s3_client, bucket, object_name):
    print(f"Deleting {bucket}/{object_name}...")
    try:
        s3_client.delete_object(Bucket=bucket, Key=object_name)
        print("Deletion successful.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while attempting to delete the file: {e}")
        return False
    return True

def create_bucket(s3_client, bucket_name):
    print(f"Creating {bucket_name}...")
    try:
        s3_client.create_bucket(Bucket=bucket_name)
        print(f"Successfully created bucket '{bucket_name}'.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while creating the bucket: {e}")
        return False
    return True

def empty_bucket(s3_client, bucket_name):
    print(f"Emptying bucket '{bucket_name}'...")
    try:
        paginator = s3_client.get_paginator('list_objects_v2')
        for page in paginator.paginate(Bucket=bucket_name):
            objects = [{'Key': obj['Key']} for obj in page.get('Contents', [])]
            if objects:
                s3_client.delete_objects(Bucket=bucket_name, Delete={'Objects': objects})
        print(f"Successfully emptied bucket '{bucket_name}'.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while emptying the bucket: {e}")
        return False
    return True

def delete_bucket(s3_client, bucket_name):
    print(f"Deleting bucket '{bucket_name}'...")
    try:
        s3_client.delete_bucket(Bucket=bucket_name)
        print(f"Successfully deleted bucket '{bucket_name}'.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while deleting the bucket: {e}")
        return False
    return True

def list_all_buckets(s3_client):
    print("Listing all buckets...")
    try:
        response = s3_client.list_buckets()
        buckets = response.get('Buckets', [])
        if not buckets:
            print("No buckets found.")
        else:
            print("Buckets found:")
            for bucket in buckets:
                print(f"- {bucket['Name']}")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while listing buckets: {e}")
        return False
    return True

def list_files_in_bucket(s3_client, bucket_name):
    print(f"Listing files in bucket '{bucket_name}'...")
    try:
        paginator = s3_client.get_paginator('list_objects_v2')
        found_any = False
        for page in paginator.paginate(Bucket=bucket_name):
            for obj in page.get('Contents', []):
                if not found_any:
                    print("Files found:")
                    found_any = True
                print(f"- {obj['Key']} (Size: {obj['Size']} bytes)")
        if not found_any:
            print(f"No files found in bucket '{bucket_name}'.")
    except (BotoCoreError, ClientError) as e:
        print(f"An exception was thrown while listing files: {e}")
        return False
    return True

if __name__ == "__main__":
    if len(sys.argv) != 13:
        print("Usage: s3_sts.py <operation: create_bucket|empty_bucket|delete_bucket|upload_file|download_file|delete_file|list_buckets|list_files> <oidc_token_endpoint> <oidc_client_id> <oidc_client_secret> <s3_compatible_endpoint> <sts_client_id> <sts_client_secret> <role_arn> <region> <bucket_name> <local_file> <remote_file>")
        sys.exit(1)

    operation = sys.argv[1]
    oidc_token_endpoint = sys.argv[2]
    oidc_client_id = sys.argv[3]
    oidc_client_secret = sys.argv[4]
    s3_compatible_endpoint = sys.argv[5]
    sts_client_id = sys.argv[6]
    sts_client_secret = sys.argv[7]
    role_arn = sys.argv[8]
    region = sys.argv[9]
    bucket_name = sys.argv[10]
    local_file = sys.argv[11]
    remote_file = sys.argv[12]
    access_token_scope = "openid profile"

    validate_args(operation, oidc_token_endpoint, oidc_client_id, s3_compatible_endpoint, sts_client_id, role_arn, region, bucket_name, local_file, remote_file)

    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "scope": access_token_scope,
        "grant_type": "client_credentials",
        "client_id": oidc_client_id,
        "client_secret": oidc_client_secret
    }
    print("\nGetting access token...")
    try:
        response = requests.post(oidc_token_endpoint, headers=headers, data=data)
        response.raise_for_status()
        access_token = response.json().get('access_token')
        print("Successfully retrieved access token.")
    except requests.exceptions.RequestException as e:
        print(f"Error getting access token: {e}")
        sys.exit(1)

    sts_client = boto3.client('sts',
        aws_access_key_id=sts_client_id,
        aws_secret_access_key=sts_client_secret,
        endpoint_url=s3_compatible_endpoint,
        region_name=region
    )
    print("Assuming role with web identity...")
    try:
        response = sts_client.assume_role_with_web_identity(
            RoleArn=role_arn,
            RoleSessionName=f'{oidc_client_id}-session',
            DurationSeconds=3600,
            WebIdentityToken=access_token
        )
        print("Successfully assumed role.")
    except Exception as e:
        print(f"Error assuming role: {e}")
        sys.exit(1)

    s3_client = boto3.client('s3',
        aws_access_key_id=response['Credentials']['AccessKeyId'],
        aws_secret_access_key=response['Credentials']['SecretAccessKey'],
        aws_session_token=response['Credentials']['SessionToken'],
        endpoint_url=s3_compatible_endpoint,
        region_name=region,
    )

    operations = {
        "create_bucket": lambda: create_bucket(s3_client, bucket_name),
        "empty_bucket": lambda: empty_bucket(s3_client, bucket_name),
        "delete_bucket": lambda: delete_bucket(s3_client, bucket_name),
        "upload_file": lambda: upload_file_to_bucket(s3_client, bucket_name, local_file, remote_file),
        "download_file": lambda: download_file_from_bucket(s3_client, bucket_name, remote_file, local_file),
        "delete_file": lambda: remove_remote_file_from_bucket(s3_client, bucket_name, remote_file),
        "list_buckets": lambda: list_all_buckets(s3_client),
        "list_files": lambda: list_files_in_bucket(s3_client, bucket_name),
    }

    if operation in operations:
        operations[operation]()
    else:
        print(f"Error: Invalid operation '{operation}'.")
        sys.exit(1)