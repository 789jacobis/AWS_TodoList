output "instance_id" {
  description = "EC2 instance ID for authorized SSM access."
  value       = aws_instance.host.id
}

output "public_ipv4" {
  description = "Current public IPv4 for the Dynu A record; recheck after restarting a stopped instance."
  value       = aws_instance.host.public_ip
}
