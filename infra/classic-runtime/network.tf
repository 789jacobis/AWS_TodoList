locals {
  web_ports = toset(["80", "443"])
}

resource "aws_security_group" "host" {
  name        = "aws-todolist-classic-host"
  description = "Public web entry and outbound web traffic for the classic host"
  vpc_id      = data.aws_subnet.classic_public.vpc_id

  tags = { Name = "aws-todolist-classic-host" }
}

resource "aws_vpc_security_group_ingress_rule" "web" {
  for_each = local.web_ports

  security_group_id = aws_security_group.host.id
  description       = "Public Caddy TCP ${each.key}"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
}

resource "aws_vpc_security_group_egress_rule" "web" {
  for_each = local.web_ports

  security_group_id = aws_security_group.host.id
  description       = "Outbound web TCP ${each.key}"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
}
