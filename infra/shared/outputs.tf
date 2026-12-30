output "vpc_id" {
  description = "Shared VPC ID."
  value       = aws_vpc.main.id
}

output "classic_public_subnet_id" {
  description = "Pass this subnet ID to classic-data and classic-runtime."
  value       = aws_subnet.classic_public.id
}

output "classic_availability_zone" {
  description = "Availability Zone used by the classic subnet."
  value       = aws_subnet.classic_public.availability_zone
}

output "vikunja_repository_url" {
  description = "Shared private ECR repository for published Vikunja images."
  value       = aws_ecr_repository.vikunja.repository_url
}
