resource "aws_ecr_repository" "vikunja" {
  name                 = "${local.name_prefix}/vikunja"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false

  encryption_configuration {
    encryption_type = "AES256"
  }

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-vikunja" })
}

resource "aws_ecs_cluster" "main" {
  name = "${local.name_prefix}-cluster"

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-cluster" })
}
