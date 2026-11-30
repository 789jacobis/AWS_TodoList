output "vpc_id" {
  description = "VPC used by the runtime layer."
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "Two AZ public subnets for ALB and the public-IP ECS service."
  value       = { for key, subnet in aws_subnet.public : key => subnet.id }
}

output "private_subnet_ids" {
  description = "Two private subnets for the RDS subnet group."
  value       = { for key, subnet in aws_subnet.private : key => subnet.id }
}

output "db_subnet_group_name" {
  description = "RDS subnet group spanning two private subnets."
  value       = aws_db_subnet_group.main.name
}

output "security_group_ids" {
  description = "Security groups for the runtime ALB, ECS task and RDS instance."
  value = {
    alb  = aws_security_group.alb.id
    task = aws_security_group.task.id
    db   = aws_security_group.db.id
  }
}

output "ecs_cluster_name" {
  description = "Empty ECS cluster retained between demonstrations."
  value       = aws_ecs_cluster.main.name
}

output "ecr_repository_url" {
  description = "Repository URL; runtime uses a tested, immutable image digest."
  value       = aws_ecr_repository.vikunja.repository_url
}

output "ecs_execution_role_arn" {
  description = "Task execution role for image pull, logs and SSM parameters."
  value       = aws_iam_role.ecs_execution.arn
}

output "ecs_task_role_arn" {
  description = "Task role with no application AWS API permissions yet."
  value       = aws_iam_role.ecs_task.arn
}

output "github_deploy_role_arn" {
  description = "GitHub Actions deploy role; it has no Terraform state access."
  value       = aws_iam_role.github_deploy.arn
}

output "ssm_parameter_arns" {
  description = "Parameter references only; no secret values are Terraform outputs."
  value = {
    db_password    = local.ssm_parameter_arns[0]
    vikunja_secret = local.ssm_parameter_arns[1]
  }
}
