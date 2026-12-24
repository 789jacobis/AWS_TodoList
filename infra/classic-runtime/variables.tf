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

variable "data_volume_id" {
  description = "data_volume_id output from infra/classic-data."
  type        = string

  validation {
    condition     = can(regex("^vol-([0-9a-f]{8}|[0-9a-f]{17})$", var.data_volume_id))
    error_message = "Use the classic-data root's EBS data volume ID."
  }
}

variable "ami_id" {
  description = "Pinned AWS Amazon Linux 2023 x86_64 AMI ID in ap-northeast-1."
  type        = string

  validation {
    condition     = can(regex("^ami-([0-9a-f]{8}|[0-9a-f]{17})$", var.ami_id))
    error_message = "Use a reviewed Amazon Linux 2023 AMI ID in ap-northeast-1."
  }
}
