variable "aws_account_id" {
  description = "ID of the AWS account authorized for this deployment."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "Use a 12-digit AWS account ID."
  }
}

variable "public_subnet_id" {
  description = "classic_public_subnet_id output from infra/shared."
  type        = string

  validation {
    condition     = can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", var.public_subnet_id))
    error_message = "Use the shared root's classic public subnet ID."
  }
}
