resource "aws_iam_role" "ec2" {
  count       = var.enable_ec2 ? 1 : 0
  name_prefix = "opspilot-ec2-"

  permissions_boundary = "arn:aws:iam::${var.aws_account_id}:policy/OpsPilotEC2Boundary"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"

        Principal = {
          Service = "ec2.amazonaws.com"
        }

        Action = "sts:AssumeRole"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "ssm" {
  count = var.enable_ec2 ? 1 : 0

  role = aws_iam_role.ec2[0].name

  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "monitoring" {
  count = var.enable_ec2 ? 1 : 0

  name = "opspilot-monitoring-policy"
  role = aws_iam_role.ec2[0].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"

        Action = [
          "ec2:DescribeInstances",
          "cloudwatch:GetMetricStatistics"
        ]

        Resource = "*"

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = var.aws_region
          }
        }
      },
      {
        Effect = "Allow"

        Action = ["s3:PutObject"]

        Resource = "${aws_s3_bucket.reports.arn}/opspilot/reports/*"

        Condition = {
          StringEquals = {
            "s3:x-amz-server-side-encryption" = "AES256"
          }
        }
      }
    ]
  })
}

resource "aws_iam_instance_profile" "ec2" {
  count       = var.enable_ec2 ? 1 : 0
  name_prefix = "opspilot-profile-"

  role = aws_iam_role.ec2[0].name
}