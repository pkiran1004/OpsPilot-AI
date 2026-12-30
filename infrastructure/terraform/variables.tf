variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "ap-south-1"
}

variable "aws_account_id" {
  description = "Authorized AWS sandbox account ID"
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "AWS account ID must contain 12 digits."
  }
}

variable "bucket_name" {
  description = "Globally unique S3 report bucket name"
  type        = string

  validation {
    condition = can(
      regex("^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", var.bucket_name)
    )
    error_message = "Enter a valid S3 bucket name."
  }
}

variable "vpc_cidr" {
  type    = string
  default = "10.100.0.0/16"
}

variable "public_subnet_cidr" {
  type    = string
  default = "10.100.1.0/24"
}

variable "private_subnet_cidr" {
  type    = string
  default = "10.100.2.0/24"
}

variable "enable_ec2" {
  description = "Explicitly enable billable EC2 lab resources"
  type        = bool
  default     = false
}