data "aws_subnet" "classic_public" {
  id = var.public_subnet_id

  tags = {
    Name    = "aws-todolist-classic-public"
    Project = "aws-todolist"
    Layer   = "shared"
  }
}

data "aws_ebs_volume" "retained" {
  filter {
    name   = "volume-id"
    values = [var.data_volume_id]
  }

  filter {
    name   = "tag:Name"
    values = ["aws-todolist-classic-data"]
  }

  filter {
    name   = "tag:Project"
    values = ["aws-todolist"]
  }

  filter {
    name   = "tag:Layer"
    values = ["classic-data"]
  }
}

data "aws_ami" "al2023" {
  owners = ["amazon"]

  filter {
    name   = "image-id"
    values = [var.ami_id]
  }

  filter {
    name   = "name"
    values = ["al2023-ami-*-x86_64"]
  }

  filter {
    name   = "architecture"
    values = ["x86_64"]
  }

  filter {
    name   = "root-device-type"
    values = ["ebs"]
  }
}

data "aws_ecr_repository" "vikunja" {
  name = "aws-todolist/vikunja"
}
