output "data_volume_id" {
  description = "Pass this retained EBS volume ID to infra/classic-runtime."
  value       = aws_ebs_volume.data.id
}

output "data_volume_availability_zone" {
  description = "Availability Zone of the retained data volume."
  value       = aws_ebs_volume.data.availability_zone
}
