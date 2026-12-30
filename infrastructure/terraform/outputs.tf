output "aws_region" {
  value = var.aws_region
}

output "vpc_id" {
  value = aws_vpc.opspilot.id
}

output "public_subnet_id" {
  value = aws_subnet.public.id
}

output "private_subnet_id" {
  value = aws_subnet.private.id
}

output "security_group_id" {
  value = aws_security_group.opspilot.id
}

output "report_bucket" {
  value = aws_s3_bucket.reports.bucket
}

output "ec2_instance_id" {
  value = try(aws_instance.lab[0].id, "")
}

output "ec2_public_ip" {
  value = try(aws_instance.lab[0].public_ip, "")
}