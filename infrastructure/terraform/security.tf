resource "aws_security_group" "opspilot" {
  name_prefix = "opspilot-lab-"
  description = "No inbound access; HTTPS outbound"
  vpc_id      = aws_vpc.opspilot.id

  tags = {
    Name = "opspilot-security-group"
  }
}

resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.opspilot.id

  cidr_ipv4   = "0.0.0.0/0"
  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}