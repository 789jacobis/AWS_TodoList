output "state_bucket_name" {
  description = "Pass this bucket name to the foundation and runtime backend init commands."
  value       = aws_s3_bucket.terraform_state.id
}
