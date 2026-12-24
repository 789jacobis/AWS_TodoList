data "aws_subnet" "classic_public" {
  id = var.public_subnet_id

  tags = {
    Name    = "aws-todolist-classic-public"
    Project = "aws-todolist"
    Layer   = "shared"
  }
}

resource "aws_ebs_volume" "data" {
  availability_zone = data.aws_subnet.classic_public.availability_zone
  type              = "gp3"
  size              = 20
  encrypted         = true

  tags = { Name = "aws-todolist-classic-data" }

  lifecycle {
    prevent_destroy = true
  }
}
