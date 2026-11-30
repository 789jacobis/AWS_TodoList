variable "state_bucket_name" {
  description = "Globally unique S3 bucket name for Terraform state. Choose this before any apply."
  type        = string

  validation {
    condition     = length(var.state_bucket_name) >= 3 && length(var.state_bucket_name) <= 63 && can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", var.state_bucket_name))
    error_message = "Use a 3-63 character, lowercase S3 bucket name."
  }
}
