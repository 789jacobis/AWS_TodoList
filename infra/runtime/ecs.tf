# Verify the exact image digest exists before a future plan can succeed.
# Scan policy is a separate M4 release gate; existence alone is insufficient.
data "aws_ecr_image" "initial" {
  repository_name = "${local.name_prefix}/vikunja"
  image_digest    = var.initial_image_digest
}

# Terraform registers the first task revision when a runtime is recreated.
# After that, GitHub Actions owns the deployed application revision.
resource "aws_ecs_task_definition" "vikunja" {
  family                   = "${local.name_prefix}-vikunja"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = local.foundation.ecs_execution_role_arn
  task_role_arn            = local.foundation.ecs_task_role_arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([{
    name      = "vikunja"
    image     = data.aws_ecr_image.initial.image_uri
    essential = true
    portMappings = [{
      containerPort = 3456
      hostPort      = 3456
      protocol      = "tcp"
    }]
    environment = [
      { name = "VIKUNJA_DATABASE_TYPE", value = "postgres" },
      { name = "VIKUNJA_DATABASE_HOST", value = aws_db_instance.main.address },
      { name = "VIKUNJA_DATABASE_PORT", value = "5432" },
      { name = "VIKUNJA_DATABASE_USER", value = "vikunja" },
      { name = "VIKUNJA_DATABASE_DATABASE", value = "vikunja" },
      { name = "VIKUNJA_SERVICE_PUBLICURL", value = "https://${var.public_hostname}/" },
      { name = "VIKUNJA_SERVICE_ENABLEREGISTRATION", value = "false" },
      { name = "VIKUNJA_SERVICE_ENABLETASKATTACHMENTS", value = "false" },
      { name = "VIKUNJA_FILES_BASEPATH", value = "/tmp/vikunja-files" }
    ]
    secrets = [
      { name = "VIKUNJA_DATABASE_PASSWORD", valueFrom = local.foundation.ssm_parameter_arns.db_password },
      { name = "VIKUNJA_SERVICE_SECRET", valueFrom = local.foundation.ssm_parameter_arns.vikunja_secret }
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.vikunja.name
        "awslogs-region"        = "ap-northeast-1"
        "awslogs-stream-prefix" = "vikunja"
      }
    }
  }])

  tags = local.common_tags
}

resource "aws_ecs_service" "vikunja" {
  name            = "${local.name_prefix}-service"
  cluster         = local.foundation.ecs_cluster_name
  task_definition = aws_ecs_task_definition.vikunja.arn
  launch_type     = "FARGATE"
  desired_count   = 1

  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200
  health_check_grace_period_seconds  = 60
  wait_for_steady_state              = true

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  network_configuration {
    subnets          = [for key in sort(keys(local.foundation.public_subnet_ids)) : local.foundation.public_subnet_ids[key]]
    security_groups  = [local.foundation.security_group_ids.task]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.vikunja.arn
    container_name   = "vikunja"
    container_port   = 3456
  }

  depends_on = [aws_lb_listener.https, aws_lb_listener.http_redirect]

  lifecycle {
    ignore_changes = [task_definition]
  }

  tags = local.common_tags
}
