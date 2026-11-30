resource "aws_cloudwatch_log_group" "vikunja" {
  name              = "/aws/ecs/${local.name_prefix}/vikunja"
  retention_in_days = 7

  tags = local.common_tags
}
