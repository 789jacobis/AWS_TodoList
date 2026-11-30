# An issued certificate for this exact hostname must exist before a Runtime
# plan can succeed. ACM DNS validation is handled as a separate prerequisite.
data "aws_acm_certificate" "issued" {
  domain      = var.public_hostname
  statuses    = ["ISSUED"]
  types       = ["AMAZON_ISSUED"]
  most_recent = true
}

resource "aws_lb" "main" {
  name               = "${local.name_prefix}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [local.foundation.security_group_ids.alb]
  subnets            = [for key in sort(keys(local.foundation.public_subnet_ids)) : local.foundation.public_subnet_ids[key]]

  enable_deletion_protection = false # This ALB is removed after a demonstration.

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-alb" })
}

resource "aws_lb_target_group" "vikunja" {
  name                 = "${local.name_prefix}-vikunja"
  port                 = 3456
  protocol             = "HTTP"
  target_type          = "ip"
  vpc_id               = local.foundation.vpc_id
  deregistration_delay = 30

  health_check {
    enabled             = true
    path                = "/health"
    protocol            = "HTTP"
    matcher             = "200"
    interval            = 30
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-vikunja" })
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.main.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = data.aws_acm_certificate.issued.arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.vikunja.arn
  }
}

resource "aws_lb_listener" "http_redirect" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type = "redirect"
    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }

  depends_on = [aws_lb_listener.https]
}
