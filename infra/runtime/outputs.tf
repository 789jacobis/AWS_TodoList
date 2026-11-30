output "https_url" {
  description = "Public URL; use only after DNS, ACM and browser TLS checks pass."
  value       = "https://${var.public_hostname}/"
}

output "alb_dns_name" {
  description = "CNAME target at the third-party DNS provider."
  value       = aws_lb.main.dns_name
}

output "ecs_service_name" {
  description = "Service whose application revision is updated by GitHub Actions."
  value       = aws_ecs_service.vikunja.name
}

output "rds_instance_identifier" {
  description = "Current runtime DB identifier; snapshots are managed separately."
  value       = aws_db_instance.main.identifier
}

output "rds_endpoint" {
  description = "Private DB endpoint, which changes when a new DB is restored."
  value       = aws_db_instance.main.endpoint
}

output "cloudwatch_log_group_name" {
  description = "Application log group for the active runtime."
  value       = aws_cloudwatch_log_group.vikunja.name
}
