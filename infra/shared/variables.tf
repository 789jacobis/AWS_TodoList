variable "aws_account_id" {
  description = "ID of the AWS account authorized for this deployment."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "Use a 12-digit AWS account ID."
  }
}

variable "availability_zone" {
  description = "Tokyo Availability Zone available to the deployment account. Keep it fixed when reusing the data volume."
  type        = string

  validation {
    condition     = can(regex("^ap-northeast-1[a-z]$", var.availability_zone))
    error_message = "Choose a standard Availability Zone in ap-northeast-1."
  }
}
