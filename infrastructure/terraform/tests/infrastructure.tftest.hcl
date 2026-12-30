mock_provider "aws" {
  mock_data "aws_ssm_parameter" {
    defaults = {
      value = "ami-0123456789abcdef0"
    }
  }
}

variables {
  aws_region     = "ap-south-1"
  aws_account_id = "123456789012"
  bucket_name    = "opspilot-terraform-test"
}

run "safe_default_configuration" {
  command = plan

  variables {
    enable_ec2 = false
  }

  assert {
    condition     = length(aws_instance.lab) == 0
    error_message = "EC2 must be disabled by default."
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.reports.block_public_acls
    error_message = "S3 public ACLs must be blocked."
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.reports.block_public_policy
    error_message = "S3 public policies must be blocked."
  }

  assert {
    condition     = aws_s3_bucket.reports.force_destroy == false
    error_message = "Automatic deletion of bucket data must be disabled."
  }

  assert {
    condition     = aws_subnet.public.map_public_ip_on_launch == false
    error_message = "Automatic public IP assignment must be disabled."
  }
}

run "ec2_secure_configuration" {
  command = plan

  variables {
    enable_ec2 = true
  }

  assert {
    condition     = length(aws_instance.lab) == 1
    error_message = "Exactly one EC2 lab instance must be configured."
  }

  assert {
    condition     = one(aws_instance.lab[0].metadata_options).http_tokens == "required"
    error_message = "IMDSv2 must be required."
  }

  assert {
    condition     = one(aws_instance.lab[0].root_block_device).encrypted
    error_message = "EC2 root volume must be encrypted."
  }
}