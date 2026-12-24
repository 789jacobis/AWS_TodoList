resource "aws_instance" "host" {
  ami                         = data.aws_ami.al2023.id
  instance_type               = "t3.small"
  subnet_id                   = data.aws_subnet.classic_public.id
  associate_public_ip_address = true
  vpc_security_group_ids      = [aws_security_group.host.id]
  iam_instance_profile        = aws_iam_instance_profile.host.name

  credit_specification {
    cpu_credits = "standard"
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type           = "gp3"
    volume_size           = 16
    encrypted             = true
    delete_on_termination = true

    tags = { Name = "aws-todolist-classic-root" }
  }

  tags = { Name = "aws-todolist-classic-host" }

  lifecycle {
    precondition {
      condition = (
        data.aws_ebs_volume.retained.encrypted &&
        data.aws_ebs_volume.retained.availability_zone == data.aws_subnet.classic_public.availability_zone
      )
      error_message = "The retained EBS volume must be encrypted and in the classic public subnet's Availability Zone."
    }
  }

  depends_on = [
    aws_iam_role_policy.session_manager,
    aws_vpc_security_group_egress_rule.web,
  ]
}

resource "aws_volume_attachment" "data" {
  # This is the requested EC2 mapping; Linux must identify the disk by volume ID.
  device_name                    = "/dev/sdf"
  instance_id                    = aws_instance.host.id
  volume_id                      = data.aws_ebs_volume.retained.id
  force_detach                   = false
  stop_instance_before_detaching = true
}
